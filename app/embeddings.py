"""
embeddings.py — Phase 1 Local Assistant (RAG)
Purpose:
- Provide a tiny, consistent embedding runner with two backends:
  1) "local": sentence-transformers loaded in-process
  2) "vllm-embeddings": call a vLLM/OpenAI-compatible /embeddings endpoint
"""

from __future__ import annotations

from typing import List, Dict, Any, Optional, cast

import numpy as np
from sentence_transformers import SentenceTransformer
import httpx
import yaml


# ----------------------------
# Small helpers
# ----------------------------
def _l2_normalize(mat: np.ndarray) -> np.ndarray:
    eps = 1e-12
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.maximum(norms, eps)
    return (mat / norms).astype(np.float32)


def _as_float32(mat: np.ndarray) -> np.ndarray:
    return mat.astype(np.float32, copy=False)


# ----------------------------
# Config loader
# ----------------------------
def load_config(path: str = "configs/rag.yaml") -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ----------------------------
# Embedding Runner
# ----------------------------
class EmbeddingRunner:
    """
    Minimal embedding facade. Backends:
      - local (sentence-transformers)
      - vllm-embeddings (OpenAI-compatible /embeddings)
    """

    def __init__(
        self,
        runner: str,
        model: str,
        batch_size: int = 64,
        normalize: bool = True,
        vllm_base_url: Optional[str] = None,
        timeout_s: float = 60.0,
        device: str = "cpu",
    ):
        self.runner = runner
        self.model = model
        self.batch_size = max(1, int(batch_size))
        self.normalize = bool(normalize)
        self.vllm_base_url = vllm_base_url.rstrip("/") if vllm_base_url else None
        self.timeout_s = float(timeout_s)
        self.device = device  # "cpu" or "cuda"

        # Attributes initialized per-backend; keep Optional for type-checkers
        self._st_model: Optional[SentenceTransformer] = None
        self._http: Optional[httpx.Client] = None

        if self.runner == "local":
            # sentence-transformers >=2.2.0 supports device=
            self._st_model = SentenceTransformer(self.model, device=self.device)
        elif self.runner == "vllm-embeddings":
            if not self.vllm_base_url:
                raise ValueError("vllm-embeddings requires vllm.base_url in config.")
            self._http = httpx.Client(timeout=self.timeout_s)
        else:
            raise ValueError(f"Unknown embeddings.runner: {self.runner}")

    # --------------- Public API ---------------
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        if self.runner == "local":
            vectors = self._embed_local(texts)
        else:
            vectors = self._embed_vllm(texts)

        vectors = _l2_normalize(vectors) if self.normalize else _as_float32(vectors)
        return vectors.tolist()

    # --------------- Backends ---------------
    def _embed_local(self, texts: List[str]) -> np.ndarray:
        # Type guard for the checker
        if self._st_model is None:
            raise RuntimeError("Local embedding backend not initialized.")
        st = cast(SentenceTransformer, self._st_model)

        embs: List[np.ndarray] = []
        for i in range(0, len(texts), self.batch_size):
            chunk = texts[i : i + self.batch_size]
            arr = st.encode(
                chunk,
                batch_size=self.batch_size,
                convert_to_numpy=True,
                normalize_embeddings=False,
                show_progress_bar=False,
            )
            embs.append(arr)
        return np.vstack(embs) if embs else np.zeros((0, 0), dtype=np.float32)

    def _embed_vllm(self, texts: List[str]) -> np.ndarray:
        if self._http is None or self.vllm_base_url is None:
            raise RuntimeError("vLLM embeddings HTTP client not initialized.")
        http = cast(httpx.Client, self._http)
        url = f"{self.vllm_base_url}/embeddings"

        embs: List[np.ndarray] = []
        for i in range(0, len(texts), self.batch_size):
            chunk = texts[i : i + self.batch_size]
            payload = {"model": self.model, "input": chunk}
            resp = http.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json().get("data", [])
            arr = np.array([item["embedding"] for item in data], dtype=np.float32)
            embs.append(arr)
        return np.vstack(embs) if embs else np.zeros((0, 0), dtype=np.float32)


# ----------------------------
# Factory
# ----------------------------
def get_embedder(cfg: Dict[str, Any]) -> EmbeddingRunner:
    emb_cfg = cfg.get("embeddings", {})
    vllm_cfg = cfg.get("vllm", {})
    return EmbeddingRunner(
        runner=emb_cfg.get("runner", "local"),
        model=emb_cfg.get("model", "BAAI/bge-small-en-v1.5"),
        batch_size=int(emb_cfg.get("batch_size", 64)),
        normalize=bool(emb_cfg.get("normalize", True)),
        vllm_base_url=vllm_cfg.get("base_url"),
        timeout_s=float(emb_cfg.get("timeout_s", 60.0)),
        device=str(emb_cfg.get("device", "cpu")),
    )


# ----------------------------
# CLI convenience (optional)
# ----------------------------
if __name__ == "__main__":
    import sys
    cfg = load_config()
    runner = get_embedder(cfg)
    inputs = sys.argv[1:] or [
        "Accountability is ownership with dignity.",
        "Decentralized execution requires clarity of intent.",
    ]
    vecs = runner.embed_texts(inputs)
    print(
        f"Embedded {len(vecs)} texts with '{runner.model}' via {runner.runner} "
        f"on device='{runner.device}'. First dim: {len(vecs[0]) if vecs else 0}"
    )
