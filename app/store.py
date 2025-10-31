"""
store.py — Phase 1 Local Assistant (RAG)
Purpose:
- Manage the local vector store (Chroma) with persistent storage
- Provide simple upsert() and query() methods using external embeddings

Reads (configs/rag.yaml):
  store.collection_name        (fallback: collection_name)
  store.persist_directory      (fallback: persist_directory)
  store.distance               ("cosine" | "l2" | "ip"; default "cosine")
  embeddings.*                 (used to build the embedder)
  vllm.base_url                (only if embeddings.runner == "vllm-embeddings")

Inputs to upsert():
  docs: list of {"id": str, "text": str, "metadata": {...}} from ingest.py

Outputs:
  - Persistent Chroma collection on disk
  - query(): normalized dict with ids, documents, metadatas, distances

Notes:
- We convert embeddings to numpy float32 arrays to satisfy Chroma’s type hints.
- We normalize Chroma’s QueryResult (.dict() or attrs) into a plain dict.
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional, Union, cast

import numpy as np
import yaml
import chromadb

# Reuse our embedding runner
from app.embeddings import get_embedder


# ----------------------------
# Config loader
# ----------------------------
def load_config(path: str = "configs/rag.yaml") -> Dict[str, Any]:
    """Load YAML config for the RAG pipeline."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def _clean_where(w):
    # Chroma treats {} as invalid; None is the correct “no filter”.
    if not w or (isinstance(w, dict) and len(w) == 0):
        return None
    # Disallow None operands (e.g., {"field": {"$ne": None}}) – replace with a broad $in
    # You can extend this if your schema grows.
    return w

# ----------------------------
# Helper: normalize Chroma query result -> dict
# ----------------------------
def _normalize_query_result(res: Any) -> Dict[str, Any]:
    """
    Chroma 0.5.x may return a pydantic object (with .dict()), or a plain dict.
    This converts it to a uniform dict with ids/documents/metadatas/distances lists.
    """
    if isinstance(res, dict):
        return res

    # pydantic BaseModel has .dict() / .model_dump()
    if hasattr(res, "model_dump"):
        return cast(Dict[str, Any], res.model_dump())
    if hasattr(res, "dict"):
        return cast(Dict[str, Any], res.dict())

    # last resort: try attribute access
    out: Dict[str, Any] = {}
    for key in ("ids", "documents", "metadatas", "distances"):
        out[key] = getattr(res, key, [])
    return out


# ----------------------------
# Vector Store Facade
# ----------------------------
class VectorStore:
    """Thin wrapper over Chroma PersistentClient."""

    def __init__(self, cfg: Dict[str, Any]):
        store_cfg = cfg.get("store", {})
        self.collection_name = store_cfg.get(
            "collection_name",
            cfg.get("collection_name", "phase1_brain"),
        )
        self.persist_directory = store_cfg.get(
            "persist_directory",
            cfg.get("persist_directory", "data/chroma"),
        )
        # distance: "cosine" | "l2" | "ip"
        self.distance = store_cfg.get("distance", "cosine")

        # Init client and collection
        self.client = chromadb.PersistentClient(path=self.persist_directory)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": self.distance},
        )

        # Prepare embedder (local or vLLM /embeddings)
        self.embedder = get_embedder(cfg)

    # --------------- Public API ---------------
    def upsert(self, docs: List[Dict[str, Any]]) -> int:
        """
        Insert or update documents with precomputed embeddings.
        Keep ids unique per chunk (we call add()).
        """
        if not docs:
            return 0

        ids = [d["id"] for d in docs]
        texts = [d["text"] for d in docs]
        metas = [d.get("metadata", {}) for d in docs]

        # Convert to numpy float32 to satisfy Chroma type expectations
        embs_list = self.embedder.embed_texts(texts)  # List[List[float]]
        embs = np.asarray(embs_list, dtype=np.float32)

        self.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metas,
            embeddings=embs,  # np.ndarray float32
        )
        return len(ids)

    def query(
        self,
        query_texts: List[str],
        n_results: int = 4,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Query by text: compute embeddings and ask Chroma.
        Returns normalized dict with ids/documents/metadatas/distances.
        """
        if not query_texts:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        q_embs_list = self.embedder.embed_texts(query_texts)  # List[List[float]]
        q_embs = np.asarray(q_embs_list, dtype=np.float32)

        res = self.collection.query(
            query_embeddings=q_embs,
            n_results=max(1, int(n_results)),
            where=_clean_where(where),   # <-- use sanitizer
        )
        return _normalize_query_result(res)

    def search(
        self,
        query: str,
        k: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None,
        metric: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Convenience wrapper that mirrors LangChain's VectorStore.search contract.
        Returns a flat list of dicts with text/metadata/score fields.
        """
        if not query:
            return []

        # Allow per-call metric override, else fall back to collection metric.
        metric = (metric or self.distance or "cosine").lower()

        q_emb = np.asarray(self.embedder.embed_texts([query]), dtype=np.float32)
        res = self.collection.query(
            query_embeddings=q_emb,
            n_results=max(1, int(k)),
            where=_clean_where(where),
            where_document=_clean_where(where_document),
        )
        norm = _normalize_query_result(res)
        ids = norm.get("ids", [[]])
        docs = norm.get("documents", [[]])
        metas = norm.get("metadatas", [[]])
        dists = norm.get("distances", [[]])

        # Chroma nests results per query; we only issued one query.
        ids = ids[0] if ids else []
        docs = docs[0] if docs else []
        metas = metas[0] if metas else []
        dists = dists[0] if dists else []

        hits: List[Dict[str, Any]] = []
        for idx, text in enumerate(docs):
            meta = metas[idx] if idx < len(metas) and metas else {}
            dist = float(dists[idx]) if idx < len(dists) and dists else None

            # Convert distance to an intuitive similarity-ish score.
            if dist is None:
                score = 0.0
            elif metric == "cosine":
                score = 1.0 - dist
            elif metric == "l2":
                score = -dist
            else:  # "ip" or anything else
                score = dist

            hits.append(
                {
                    "id": ids[idx] if idx < len(ids) else None,
                    "text": text,
                    "metadata": meta or {},
                    "score": float(score),
                }
            )
        return hits


# ----------------------------
# CLI convenience
# ----------------------------
if __name__ == "__main__":
    """
    Smoke test:
    - Loads config
    - Creates (or opens) collection
    - Prints collection name and a sample query distance
    """
    cfg = load_config()
    vs = VectorStore(cfg)
    res = vs.query(["hello world"], n_results=1)
    dists = res.get("distances", [[]])
    sample = dists[0][0] if dists and dists[0] else "n/a"
    print(
        f"Collection '{vs.collection_name}' ready at '{vs.persist_directory}'. "
        f"Sample distance: {sample}"
    )
