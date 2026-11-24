"""Klien Async ke Ollama Local API (/api/chat dengan Native Tool Calling & /api/embed)."""

import json
import re
from typing import Any, Dict, List, Optional

import httpx

from app.config import OLLAMA_BASE_URL, DEFAULT_CHAT_MODEL, DEFAULT_EMBED_MODEL


class OllamaClient:
    def __init__(self, base_url: str = OLLAMA_BASE_URL):
        self.base_url = base_url.rstrip("/")

    async def health_and_models(self) -> Dict[str, Any]:
        """Cek konektivitas Ollama & daftar model yang terpasang lokal."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                models = [m["name"] for m in data.get("models", [])]
                chat_models = [
                    m for m in models if "embed" not in m.lower() and "bge" not in m.lower()
                ]
                embed_models = [
                    m for m in models if "embed" in m.lower() or "bge" in m.lower()
                ]
                return {
                    "online": True,
                    "models": models,
                    "chat_models": chat_models,
                    "embed_models": embed_models,
                }
        except Exception as exc:
            return {
                "online": False,
                "error": str(exc),
                "models": [],
                "chat_models": [],
                "embed_models": [],
            }

    async def chat(
        self,
        messages: List[Dict[str, Any]],
        model: str = DEFAULT_CHAT_MODEL,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.1,
        response_format: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Panggil Ollama /api/chat dengan dukungan native function/tool calling."""
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_ctx": 6144,
                "num_predict": 1024,
                "repeat_penalty": 1.04,
            },
        }
        if tools:
            payload["tools"] = tools
        if response_format:
            payload["format"] = response_format

        async with httpx.AsyncClient(timeout=180.0) as client:
            resp = await client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()

        msg = data.get("message", {})
        content = msg.get("content", "") or ""
        tool_calls = msg.get("tool_calls") or []

        # Fallback parser ringan jika model kecil menuliskan tool call di teks JSON
        if tools and not tool_calls and content:
            parsed = self._try_extract_text_tool_calls(content, tools)
            if parsed:
                tool_calls = parsed

        return {
            "content": content,
            "tool_calls": tool_calls,
            "raw": data,
        }

    def _try_extract_text_tool_calls(
        self, content: str, tools: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        valid_names = {t["function"]["name"] for t in tools if "function" in t}
        extracted: List[Dict[str, Any]] = []
        # Cari blok JSON {"name": "...", "arguments": {...}}
        matches = re.findall(r"\{[^{}]*\"name\"\s*:\s*\"[^\"]+\"[^{}]*\"arguments\"\s*:\s*\{[^{}]*\}[^{}]*\}", content, flags=re.DOTALL)
        for m in matches:
            try:
                obj = json.loads(m)
                name = obj.get("name")
                args = obj.get("arguments", {})
                if name in valid_names and isinstance(args, dict):
                    extracted.append({"function": {"name": name, "arguments": args}})
            except Exception:
                continue
        return extracted

    async def embed(
        self, text: str, model: str = DEFAULT_EMBED_MODEL
    ) -> Optional[List[float]]:
        """Menghasilkan vector embedding via Ollama /api/embed (atau fallback None)."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/embed",
                    json={"model": model, "input": text},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    embeddings = data.get("embeddings")
                    if embeddings and len(embeddings) > 0:
                        return embeddings[0]
                # Fallback endpoint lama /api/embeddings
                resp2 = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": model, "prompt": text},
                )
                if resp2.status_code == 200:
                    emb = resp2.json().get("embedding")
                    if emb:
                        return emb
        except Exception:
            return None
        return None


ollama_client = OllamaClient()
