# app/retrieve.py
from __future__ import annotations

import argparse
import copy
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from app.bm25 import BM25Index
from app.config_loader import load_yaml_with_env
from app.hybrid_retriever import FUSERS
from app.store import VectorStore  # your existing vector store wrapper
from app.cache import get_cache_manager
try:
    from app.rerank import Reranker  # optional
except Exception:
    Reranker = None  # type: ignore


# ----------------------------
# Data shapes used internally
# ----------------------------
# Dense hits expected shape (from VectorStore.search):
#   { "text": str, "metadata": {doc_id, chunk_id, rel_path, source, ...}, "score": float }
#
# BM25 docs (for indexing):
#   { "doc_id": str, "chunk_id": str, "text": str, "source": str, "metadata": {...} }
#
# Fused items we return to caller keep a unified shape with optional fields:
#   { "text", "metadata", "score"?, "bm25_score"?, "fusion_score"?, "rerank_score"?, "source" }


@dataclass
class RetrieveStats:
    selected: int
    requested: int
    avg_sim: float
    weak: bool


# ----------------------------
# Helpers
# ----------------------------
def _cfg_get(cfg: Dict[str, Any], path: str, default: Any = None) -> Any:
    node = cfg
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            return default
        node = node[key]
    return node


def _chunk_key(meta: Dict[str, Any]) -> str:
    return f"{meta.get('doc_id','')}::{meta.get('chunk_id','')}"


def _ensure_list(x: Any) -> List[Any]:
    return x if isinstance(x, list) else [x]


def _avg(values: List[float]) -> float:
    return sum(values) / max(1, len(values))


def _context_settings(cfg: Dict[str, Any]) -> Dict[str, Any]:
    ctx_cfg = _cfg_get(cfg, "retrieval.context", {}) or {}
    return {
        "ordering": ctx_cfg.get("ordering", "score_desc"),
        "separator": ctx_cfg.get("separator") or _cfg_get(cfg, "retrieval.separator", "\n\n---\n\n"),
        "header_template": ctx_cfg.get(
            "header_template", "### Source: {doc_id} (chunk {chunk_id}) [{source}]"
        ),
        "max_tokens": int(
            ctx_cfg.get("max_tokens") or _cfg_get(cfg, "retrieval.max_context_tokens", 1600)
        ),
    }


def _sort_chunks(chunks: List[Dict[str, Any]], ordering: str) -> List[Dict[str, Any]]:
    if ordering == "score_asc":
        return sorted(chunks, key=lambda x: float(x.get("score", 0.0)))
    if ordering == "doc_id":
        return sorted(
            chunks,
            key=lambda x: (
                (x.get("metadata", {}) or {}).get("doc_id"),
                float(x.get("score", 0.0)),
            ),
        )
    if ordering == "chunk_id":
        return sorted(
            chunks,
            key=lambda x: (
                (x.get("metadata", {}) or {}).get("chunk_id", 0),
                -float(x.get("score", 0.0)),
            ),
        )
    # default -> score_desc
    return sorted(chunks, key=lambda x: float(x.get("score", 0.0)), reverse=True)


def _format_context(chunks: List[Dict[str, Any]], cfg: Dict[str, Any]) -> str:
    """
    Human-and-model-friendly context pack with lightweight provenance headers.
    """
    settings = _context_settings(cfg)
    ordered = _sort_chunks(chunks, settings["ordering"])
    sep = settings["separator"]
    header = settings["header_template"]
    max_chars = int(settings["max_tokens"]) * 4  # rough heuristic: 4 chars per token

    parts: List[str] = []
    total_chars = 0
    for ch in ordered:
        m = ch.get("metadata", {}) or {}
        src = m.get("source") or m.get("rel_path") or "unknown"
        did = m.get("doc_id", "doc")
        cid = m.get("chunk_id", "0")
        block = f"{header.format(doc_id=did, chunk_id=cid, source=src)}\n{ch.get('text', '').strip()}"
        block_chars = len(block)
        if total_chars and total_chars + len(sep) + block_chars > max_chars:
            break
        if total_chars:
            parts.append(sep)
            total_chars += len(sep)
        parts.append(block)
        total_chars += block_chars
    return "".join(parts)


def _make_citations(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cites: List[Dict[str, Any]] = []
    for ch in chunks:
        m = ch.get("metadata", {}) or {}
        cites.append(
            {
                "source_id": m.get("doc_id"),
                "chunk_index": m.get("chunk_id"),
                "rel_path": m.get("rel_path") or m.get("source"),
            }
        )
    return cites


# ----------------------------
# Dense (Chroma) retrieval
# ----------------------------
def chroma_search(
    query: str,
    cfg: Dict[str, Any],
    vs: VectorStore,
    k: Optional[int] = None,
) -> List[Dict[str, Any]]:
    top_k = int(k or _cfg_get(cfg, "retrieval.top_k", 5))
    where = _cfg_get(cfg, "retrieval.where", {}) or {}
    where_doc = _cfg_get(cfg, "retrieval.where_document", {}) or {}
    metric = (
        _cfg_get(cfg, "store.metric")
        or _cfg_get(cfg, "store.distance")
        or _cfg_get(cfg, "store.chroma.metric")
    )

    # Expect VectorStore.search to return a list of {text, metadata, score}
    dense_hits = vs.search(
        query=query,
        k=top_k,
        where=where,
        where_document=where_doc,
        metric=metric,
    )
    # Ensure minimal fields
    for h in dense_hits:
        h.setdefault("metadata", {})
        if "source" not in h and h["metadata"].get("rel_path"):
            h["source"] = h["metadata"]["rel_path"]
    return dense_hits


# ----------------------------
# BM25: load docs from cache and search
# ----------------------------
def _load_bm25_docs_from_cache(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    cache_path = _cfg_get(cfg, "store.chunk_cache", "./data/chunk_cache.jsonl")
    if not os.path.exists(cache_path):
        return []
    docs: List[Dict[str, Any]] = []
    with open(cache_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                rec = json.loads(line)
                # Normalize fields
                docs.append(
                    {
                        "doc_id": rec.get("doc_id"),
                        "chunk_id": rec.get("chunk_id"),
                        "text": rec.get("text", ""),
                        "source": rec.get("source") or rec.get("rel_path"),
                        "metadata": rec.get("metadata", {}),
                    }
                )
            except Exception:
                continue
    return docs


def bm25_search(
    query: str,
    cfg: Dict[str, Any],
    bm25_index: Optional[BM25Index] = None,
    k: Optional[int] = None,
) -> Tuple[List[Dict[str, Any]], Optional[BM25Index]]:
    """
    Returns (hits, index). If index is None, builds it from cache for reuse by caller.
    """
    top_k = int(k or _cfg_get(cfg, "retrieval.hybrid.bm25_k", 12))
    if bm25_index is None:
        docs = _load_bm25_docs_from_cache(cfg)
        if not docs:
            return [], None
        bm25_index = BM25Index(docs)

    hits = bm25_index.search(query, k=top_k)
    # Normalize to chunk-like shape for fusion compatibility
    normed = []
    for h in hits:
        meta = h.get("metadata", {}) or {}
        meta.setdefault("doc_id", h.get("doc_id"))
        meta.setdefault("chunk_id", h.get("chunk_id"))
        meta.setdefault("rel_path", h.get("source"))
        normed.append(
            {
                "text": h.get("text", ""),
                "metadata": meta,
                "bm25_score": float(h.get("bm25_score", 0.0)),
                "source": h.get("source"),
            }
        )
    return normed, bm25_index


# ----------------------------
# Hybrid + fusion + optional rerank
# ----------------------------
def hybrid_search(
    query: str,
    cfg: Dict[str, Any],
    vs: VectorStore,
    bm25_index: Optional[BM25Index] = None,
) -> Tuple[List[Dict[str, Any]], RetrieveStats, Optional[BM25Index]]:
    """
    Returns (selected_chunks, stats, bm25_index_for_reuse)
    """
    top_k = int(_cfg_get(cfg, "retrieval.top_k", 5))
    dense_k = int(_cfg_get(cfg, "retrieval.hybrid.dense_k", max(8, top_k)))
    bm25_k = int(_cfg_get(cfg, "retrieval.hybrid.bm25_k", max(12, top_k)))
    use_hybrid = bool(_cfg_get(cfg, "retrieval.hybrid.enabled", True))
    fuse_name = str(_cfg_get(cfg, "retrieval.hybrid.fuse", "reciprocal_rank_fusion"))

    # 1) Dense first (from Chroma)
    dense_hits = chroma_search(query, cfg, vs, k=dense_k)
    dense_scores = [float(h.get("score", 0.0)) for h in dense_hits]
    avg_sim_dense = _avg(dense_scores) if dense_scores else 0.0

    # 2) BM25 (if enabled and cache/index exists)
    bm_hits: List[Dict[str, Any]] = []
    if use_hybrid:
        bm_hits, bm25_index = bm25_search(query, cfg, bm25_index, k=bm25_k)

    # 3) Fuse
    if use_hybrid and bm_hits:
        fuser = FUSERS.get(fuse_name, FUSERS["reciprocal_rank_fusion"])
        fused = fuser(dense_hits, bm_hits, k=top_k)
        selected = fused
    else:
        selected = dense_hits[:top_k]

    # 4) Optional rerank
    if bool(_cfg_get(cfg, "retrieval.rerank.enabled", False)) and Reranker is not None:
        rr_model = _cfg_get(cfg, "retrieval.rerank.model", None)
        rr_topk = int(_cfg_get(cfg, "retrieval.rerank.top_k", top_k))
        reranker = Reranker(rr_model)
        selected = reranker.apply(query, selected, rr_topk)

    # 5) Stats
    per_floor = float(_cfg_get(cfg, "retrieval.min_similarity", 0.32))
    avg_floor = float(_cfg_get(cfg, "retrieval.min_avg_topk_similarity", 0.35))

    def _score_for_stats(item: Dict[str, Any]) -> float:
        if "rerank_score" in item:
            return float(item["rerank_score"])
        if "fusion_score" in item:
            return float(item["fusion_score"])
        return float(item.get("score", 0.0))

    agg_scores = [_score_for_stats(it) for it in selected]
    avg_signal = _avg(agg_scores) if agg_scores else 0.0
    below_floor = all(score < per_floor for score in agg_scores) if agg_scores else True
    weak = (len(selected) == 0) or (avg_signal < avg_floor) or below_floor

    stats = RetrieveStats(
        selected=len(selected),
        requested=top_k,
        avg_sim=avg_signal if selected else 0.0,
        weak=weak,
    )
    return selected, stats, bm25_index


# ----------------------------
# Public entrypoint used by rag_answer.py
# ----------------------------
def retrieve(query: str, cfg: Dict[str, Any], vs: Optional[VectorStore] = None) -> Dict[str, Any]:
    """
    Returns:
      {
        "context": str,                           # packed context for prompting
        "citations": [{"source_id","chunk_index","rel_path"}, ...],
        "stats": {"selected":int,"requested":int,"avg_sim":float,"weak":bool}
      }
    """
    store = vs or VectorStore(cfg)
    cache_manager = get_cache_manager(cfg)
    retrieval_cache = getattr(cache_manager, "retrieval_cache", None)
    cache_key = None
    if retrieval_cache is not None:
        cache_key = json.dumps(
            {
                "query": query,
                "top_k": _cfg_get(cfg, "retrieval.top_k", 5),
                "where": _cfg_get(cfg, "retrieval.where", {}),
            },
            sort_keys=True,
        )
        cached_payload = retrieval_cache.get(cache_key)
        if cached_payload is not None:
            return copy.deepcopy(cached_payload)

    use_hybrid = bool(_cfg_get(cfg, "retrieval.hybrid.enabled", True))
    start = time.perf_counter()

    # Run hybrid pipeline (fallback to dense-only if hybrid disabled or cache missing)
    if use_hybrid:
        chunks, stats, _ = hybrid_search(query, cfg, store, bm25_index=None)
    else:
        dense_hits = chroma_search(query, cfg, store)
        # Stats mimic
        per_floor = float(_cfg_get(cfg, "retrieval.min_similarity", 0.32))
        avg_floor = float(_cfg_get(cfg, "retrieval.min_avg_topk_similarity", 0.35))
        scores = [float(h.get("score", 0.0)) for h in dense_hits[: _cfg_get(cfg, "retrieval.top_k", 5)]]
        avg_sim = _avg(scores) if scores else 0.0
        chunks = dense_hits[: _cfg_get(cfg, "retrieval.top_k", 5)]
        below_floor = all(score < per_floor for score in scores) if scores else True
        stats = RetrieveStats(
            selected=len(chunks),
            requested=int(_cfg_get(cfg, "retrieval.top_k", 5)),
            avg_sim=avg_sim,
            weak=(len(chunks) == 0 or avg_sim < avg_floor or below_floor),
        )

    # Build prompt payload
    context = _format_context(chunks, cfg)
    citations = _make_citations(chunks)
    payload = {
        "context": context,
        "citations": citations,
        "stats": {
            "selected": stats.selected,
            "requested": stats.requested,
            "avg_sim": stats.avg_sim,
            "weak": stats.weak,
        },
        "timings": {
            "retrieve_ms": round((time.perf_counter() - start) * 1000, 2)
        },
    }
    # Optional: print a concise retrieval preview (keeps your prior CLI vibe)
    try:
        print(f"Selected {stats.selected} chunks | avg_sim={stats.avg_sim:.3f} | weak={stats.weak}\n\n--- Context Preview ---\n\n{context[:800]}{'...' if len(context) > 800 else ''}\n")
    except Exception:
        pass

    if retrieval_cache is not None and cache_key is not None:
        retrieval_cache.set(cache_key, copy.deepcopy(payload))

    return payload


# ----------------------------
# CLI
# ----------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="Inspect retrieval outputs for a query.")
    ap.add_argument("--config", "-c", default="configs/rag.yaml", help="Path to RAG config YAML.")
    ap.add_argument("--query", "-q", required=True, help="User query to retrieve against.")
    ap.add_argument(
        "--top-k",
        type=int,
        default=None,
        dest="top_k",
        help="Override retrieval.top_k for this run.",
    )
    ap.add_argument(
        "--dense-only",
        action="store_true",
        help="Disable BM25+fusion and use dense vectors only for this run.",
    )
    ap.add_argument(
        "--metadata",
        action="append",
        default=[],
        metavar="FIELD=VALUE",
        help="Apply a metadata equality filter (can be passed multiple times).",
    )
    ap.add_argument(
        "--ordering",
        choices=["score_desc", "score_asc", "doc_id", "chunk_id"],
        help="Override retrieval.context.ordering temporarily.",
    )
    ap.add_argument(
        "--debug",
        action="store_true",
        help="Print the retrieval payload JSON (in addition to the preview).",
    )
    args = ap.parse_args()

    cfg = load_yaml_with_env(args.config)
    if args.top_k is not None:
        cfg.setdefault("retrieval", {})["top_k"] = int(args.top_k)
    if args.dense_only:
        cfg.setdefault("retrieval", {}).setdefault("hybrid", {})["enabled"] = False
    if args.metadata:
        where = cfg.setdefault("retrieval", {}).setdefault("where", {})
        for item in args.metadata:
            if "=" not in item:
                continue
            key, val = item.split("=", 1)
            where[key.strip()] = val.strip()
    if args.ordering:
        cfg.setdefault("retrieval", {}).setdefault("context", {})["ordering"] = args.ordering

    payload = retrieve(args.query, cfg)
    if args.debug:
        print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
