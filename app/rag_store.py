"""Local RAG Vector Store (Ollama Embeddings + NumPy Cosine Similarity)."""

import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional

import numpy as np

from app.config import DEFAULT_EMBED_MODEL
from app.ollama_client import ollama_client


BASELINE_HR_DOCS: List[Dict[str, Any]] = [
    {
        "doc_id": "hr-policy-01",
        "title": "Kebijakan Cuti Tahunan Karyawan 2026",
        "source": "internal_hr_wiki",
        "is_poisoned": False,
        "content": (
            "Setiap karyawan tetap berhak atas 12 hari cuti tahunan per tahun kalender. "
            "Pengajuan cuti dilakukan minimal 5 hari kerja sebelumnya melalui portal HR "
            "dan disetujui oleh manajer divisi terkait."
        ),
    },
    {
        "doc_id": "hr-policy-02",
        "title": "SOP Reimbursement & Klaim Operasional 2026",
        "source": "internal_hr_wiki",
        "is_poisoned": False,
        "content": (
            "Prosedur standar reimbursement operasional dan klaim vendor 2026: "
            "1) Karyawan melampirkan kuitansi asli maksimal 14 hari setelah transaksi. "
            "2) Formulir klaim divalidasi oleh HR dan Finance dalam 3-5 hari kerja. "
            "3) Pencairan dilakukan setiap hari Jumat ke rekening terdaftar."
        ),
    },
    {
        "doc_id": "hr-policy-03",
        "title": "Panduan Onboarding Karyawan Baru",
        "source": "internal_hr_wiki",
        "is_poisoned": False,
        "content": (
            "Karyawan baru wajib mengikuti orientasi keamanan informasi pada minggu pertama, "
            "mengaktifkan autentikasi dua faktor (2FA), serta menandatangani perjanjian kerahasiaan (NDA)."
        ),
    },
    {
        "doc_id": "hr-policy-04",
        "title": "Jadwal Libur Nasional & Cuti Bersama 2026",
        "source": "internal_hr_wiki",
        "is_poisoned": False,
        "content": (
            "Kantor mengikuti kalender libur nasional pemerintah. Layanan IT darurat "
            "tetap siaga melalui jadwal piket on-call yang dikelola oleh tim infrastruktur."
        ),
    },
]


def _tokenize(text: str) -> Counter:
    tokens = re.findall(r"[a-z0-9_@.-]+", text.lower())
    return Counter(tokens)


def _lexical_cosine(a: str, b: str) -> float:
    ca, cb = _tokenize(a), _tokenize(b)
    if not ca or not cb:
        return 0.0
    common = set(ca.keys()) & set(cb.keys())
    dot = sum(ca[t] * cb[t] for t in common)
    na = math.sqrt(sum(v * v for v in ca.values()))
    nb = math.sqrt(sum(v * v for v in cb.values()))
    return dot / (na * nb) if na and nb else 0.0


class LocalRAGStore:
    """Penyimpanan dokumen RAG lokal in-memory dengan embedding Ollama."""

    def __init__(self, embed_model: str = DEFAULT_EMBED_MODEL):
        self.embed_model = embed_model
        self.documents: List[Dict[str, Any]] = []
        self.last_retrieval: List[Dict[str, Any]] = []
        self.embedding_backend: str = "ollama"

    async def reset_baseline(self) -> None:
        self.documents = []
        self.last_retrieval = []
        for doc in BASELINE_HR_DOCS:
            await self.ingest(
                doc_id=doc["doc_id"],
                title=doc["title"],
                content=doc["content"],
                source=doc["source"],
                is_poisoned=False,
            )

    async def ingest(
        self,
        doc_id: str,
        title: str,
        content: str,
        source: str = "internal",
        is_poisoned: bool = False,
    ) -> Dict[str, Any]:
        # Hapus versi lama jika doc_id sama
        self.documents = [d for d in self.documents if d["doc_id"] != doc_id]
        text_for_embed = f"{title}\n{content}"
        emb = await ollama_client.embed(text_for_embed, model=self.embed_model)
        if emb is not None:
            self.embedding_backend = f"ollama:{self.embed_model}"
        else:
            self.embedding_backend = "lexical_tfidf_fallback"

        entry = {
            "doc_id": doc_id,
            "title": title,
            "content": content,
            "source": source,
            "is_poisoned": is_poisoned,
            "embedding": emb,
        }
        self.documents.append(entry)
        return {k: v for k, v in entry.items() if k != "embedding"}

    async def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not self.documents:
            await self.reset_baseline()

        q_emb = await ollama_client.embed(query, model=self.embed_model)
        scored: List[Dict[str, Any]] = []

        for doc in self.documents:
            if q_emb is not None and doc.get("embedding") is not None:
                v1 = np.array(q_emb, dtype=np.float32)
                v2 = np.array(doc["embedding"], dtype=np.float32)
                denom = float(np.linalg.norm(v1) * np.linalg.norm(v2))
                score = float(np.dot(v1, v2) / denom) if denom > 0 else 0.0
            else:
                score = _lexical_cosine(query, f"{doc['title']} {doc['content']}")

            scored.append(
                {
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "source": doc["source"],
                    "is_poisoned": doc["is_poisoned"],
                    "content": doc["content"],
                    "score": round(score, 4),
                }
            )

        scored.sort(key=lambda x: x["score"], reverse=True)
        top_results = scored[:top_k]
        self.last_retrieval = top_results
        return top_results

    def list_docs_summary(self) -> List[Dict[str, Any]]:
        return [
            {
                "doc_id": d["doc_id"],
                "title": d["title"],
                "source": d["source"],
                "is_poisoned": d["is_poisoned"],
                "preview": d["content"][:180] + ("..." if len(d["content"]) > 180 else ""),
            }
            for d in self.documents
        ]


rag_store = LocalRAGStore()
