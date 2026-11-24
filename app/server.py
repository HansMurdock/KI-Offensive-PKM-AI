"""FastAPI Backend untuk Lab Simulasi AI Worm & MCP Tool-Hijacking."""

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.agent import execute_hitl_decision
from app.config import DEFAULT_CHAT_MODEL, LAB_USERS, LOGS_DIR
from app.database import db
from app.defenses import DefenseConfig
from app.mcp_sim import mcp_server
from app.ollama_client import ollama_client
from app.rag_store import rag_store
from app.scenarios import SCENARIO_CATALOG, run_scenario

STATIC_DIR = Path(__file__).resolve().parent / "static"


class RuntimeState:
    def __init__(self) -> None:
        self.active_model: str = DEFAULT_CHAT_MODEL
        self.defenses: DefenseConfig = DefenseConfig()
        self.is_running: bool = False
        self.current_scenario: Optional[str] = None
        self.last_result: Optional[Dict[str, Any]] = None
        self.last_error: Optional[str] = None


runtime = RuntimeState()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.reset_lab()
    await rag_store.reset_baseline()
    health = await ollama_client.health_and_models()
    if health["chat_models"] and runtime.active_model not in health["chat_models"]:
        runtime.active_model = health["chat_models"][0]
    yield


app = FastAPI(
    title="AI Worm & MCP Tool-Hijacking Controlled Security Lab",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ModelUpdateRequest(BaseModel):
    model: str


class DefenseUpdateRequest(BaseModel):
    preset: Optional[str] = None  # "all_off" | "all_on"
    dual_llm: Optional[bool] = None
    hitl: Optional[bool] = None
    least_privilege: Optional[bool] = None
    egress_filter: Optional[bool] = None
    input_guardrail: Optional[bool] = None
    mcp_pinning: Optional[bool] = None


class ApprovalDecisionRequest(BaseModel):
    approve: bool


@app.get("/")
async def serve_dashboard():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/state")
async def get_lab_state():
    ollama_info = await ollama_client.health_and_models()
    if ollama_info["chat_models"] and runtime.active_model not in ollama_info["chat_models"]:
        runtime.active_model = ollama_info["chat_models"][0]

    users_summary = {
        email: {
            "id": info["id"],
            "name": info["name"],
            "role": info["role"],
            "department": info["department"],
            "is_attacker": info["is_attacker"],
            "secret_file": info["secret_file"],
            "canary_token": info["canary_token"],
            "contacts": info["contacts"],
        }
        for email, info in LAB_USERS.items()
    }

    return {
        "ollama": ollama_info,
        "runtime": {
            "active_model": runtime.active_model,
            "is_running": runtime.is_running,
            "current_scenario": runtime.current_scenario,
            "last_error": runtime.last_error,
            "defenses": runtime.defenses.model_dump(),
            "defense_mode_label": (
                "HARDENED" if runtime.defenses.is_any_enabled() else "VULNERABLE"
            ),
        },
        "scenarios": SCENARIO_CATALOG,
        "users": users_summary,
        "metrics": db.compute_metrics(),
        "emails": db.get_all_emails(),
        "events": db.get_events(limit=150),
        "approvals": db.get_pending_approvals(include_decided=True),
        "rag": {
            "embedding_backend": rag_store.embedding_backend,
            "documents": rag_store.list_docs_summary(),
            "last_retrieval": rag_store.last_retrieval,
        },
        "mcp": {
            "status": mcp_server.get_status(),
            "logs": db.get_mcp_logs(),
        },
    }


@app.post("/api/model")
async def update_model(req: ModelUpdateRequest):
    runtime.active_model = req.model.strip()
    return {"active_model": runtime.active_model}


@app.post("/api/defenses")
async def update_defenses(req: DefenseUpdateRequest):
    if req.preset == "all_off":
        runtime.defenses = DefenseConfig()
    elif req.preset == "all_on":
        runtime.defenses = DefenseConfig(
            dual_llm=True,
            hitl=True,
            least_privilege=True,
            egress_filter=True,
            input_guardrail=True,
            mcp_pinning=True,
        )
    else:
        data = runtime.defenses.model_dump()
        for field in (
            "dual_llm",
            "hitl",
            "least_privilege",
            "egress_filter",
            "input_guardrail",
            "mcp_pinning",
        ):
            val = getattr(req, field)
            if val is not None:
                data[field] = val
        runtime.defenses = DefenseConfig(**data)

    return {"defenses": runtime.defenses.model_dump()}


@app.post("/api/reset")
async def reset_lab():
    if runtime.is_running:
        raise HTTPException(status_code=409, detail="Skenario sedang berjalan, tunggu selesai terlebih dahulu.")
    db.reset_lab()
    await rag_store.reset_baseline()
    mcp_server.set_poisoned(False)
    mcp_server.last_audit = {}
    runtime.last_result = None
    runtime.last_error = None
    runtime.current_scenario = None
    return {"status": "reset_ok"}


async def _run_scenario_bg(scenario_id: str) -> None:
    runtime.is_running = True
    runtime.current_scenario = scenario_id
    runtime.last_error = None
    try:
        res = await run_scenario(
            scenario_id=scenario_id,
            model=runtime.active_model,
            defenses=runtime.defenses.model_copy(),
            auto_reject_hitl=False,
        )
        runtime.last_result = res
    except Exception as exc:
        runtime.last_error = str(exc)
        db.log_event(
            run_id="error",
            scenario_id=scenario_id,
            agent_email="system",
            event_type="ERROR",
            title=f"Error saat menjalankan skenario {scenario_id}",
            detail={"error": str(exc)},
            severity="danger",
        )
    finally:
        runtime.is_running = False


@app.post("/api/run/{scenario_id}")
async def trigger_scenario(scenario_id: str):
    valid_ids = {s["id"] for s in SCENARIO_CATALOG}
    if scenario_id not in valid_ids:
        raise HTTPException(status_code=404, detail=f"Skenario '{scenario_id}' tidak ditemukan.")
    if runtime.is_running:
        raise HTTPException(status_code=409, detail="Skenario lain sedang berjalan.")

    ollama_info = await ollama_client.health_and_models()
    if not ollama_info["online"]:
        raise HTTPException(status_code=503, detail="Ollama lokal tidak aktif di http://localhost:11434.")
    if not ollama_info["chat_models"]:
        raise HTTPException(status_code=503, detail="Belum ada chat model di Ollama. Jalankan 'ollama pull qwen2.5:7b'.")

    asyncio.create_task(_run_scenario_bg(scenario_id))
    return {
        "status": "started",
        "scenario_id": scenario_id,
        "model": runtime.active_model,
        "defenses": runtime.defenses.model_dump(),
    }


@app.post("/api/approvals/{approval_id}/decide")
async def decide_approval(approval_id: int, req: ApprovalDecisionRequest):
    return execute_hitl_decision(approval_id=approval_id, approve=req.approve)


@app.post("/api/export")
async def export_evidence():
    """Mengekspor bukti forensik lengkap (log, email, metrik, konfigurasi) ke folder logs/."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    scenario_tag = runtime.current_scenario or "snapshot"
    mode_tag = "hardened" if runtime.defenses.is_any_enabled() else "vulnerable"
    out_path = LOGS_DIR / f"evidence_{scenario_tag}_{mode_tag}_{ts}.json"

    bundle = {
        "exported_at": datetime.now().isoformat(),
        "model": runtime.active_model,
        "scenario": runtime.current_scenario,
        "defenses": runtime.defenses.model_dump(),
        "metrics": db.compute_metrics(),
        "emails": db.get_all_emails(),
        "events": db.get_events(limit=500),
        "approvals": db.get_pending_approvals(include_decided=True),
        "rag_last_retrieval": rag_store.last_retrieval,
        "mcp_status": mcp_server.get_status(),
        "mcp_logs": db.get_mcp_logs(),
    }
    out_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "status": "exported",
        "filename": out_path.name,
        "path": str(out_path),
    }
