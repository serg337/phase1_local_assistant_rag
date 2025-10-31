# app/hybrid_retriever.py
from __future__ import annotations
from typing import List, Dict, Any
import math


# Expect dense hits shaped like: {"text", "metadata", "score", "source"}
# BM25 hits shaped like: {"text", "metadata", "bm25_score", "source"}


_DEF_K = 5


def reciprocal_rank_fusion(dense: List[Dict[str, Any]], bm25: List[Dict[str, Any]], k: int = _DEF_K) -> List[Dict[str, Any]]:
    # Build ID key (doc_id+chunk_id) to combine ranks
    def _key(d):
        m = d.get("metadata", {})
        return f"{m.get('doc_id','')}::{m.get('chunk_id','')}"


    rrf = {}
    for rank, d in enumerate(dense, start=1):
        rrf.setdefault(_key(d), {"item": d, "rrf": 0.0})
        rrf[_key(d)]["rrf"] += 1.0 / (60.0 + rank)
    for rank, d in enumerate(bm25, start=1):
        rrf.setdefault(_key(d), {"item": d, "rrf": 0.0})
        rrf[_key(d)]["rrf"] += 1.0 / (60.0 + rank)


    fused = sorted(rrf.values(), key=lambda x: x["rrf"], reverse=True)
    out = []
    for node in fused[:k]:
        it = node["item"].copy()
        it["fusion_score"] = node["rrf"]
        out.append(it)
    return out


def sum_zscore(dense: List[Dict[str, Any]], bm25: List[Dict[str, Any]], k: int = _DEF_K) -> List[Dict[str, Any]]:
    import numpy as np
    def z(x):
        if len(x) == 0:
            return []
        arr = np.asarray(x, dtype=float)
        return (arr - arr.mean()) / (arr.std() + 1e-6)


    # Align by key and sum z-scores of dense.score and bm25_score
    def _key(d):
        m = d.get("metadata", {})
        return f"{m.get('doc_id','')}::{m.get('chunk_id','')}"


    pool = {}
    for d in dense:
        pool.setdefault(_key(d), {}).update({"dense": d})
    for b in bm25:
        pool.setdefault(_key(b), {}).update({"bm25": b})


    # collect scores
    d_scores = [v["dense"]["score"] for v in pool.values() if "dense" in v]
    b_scores = [v["bm25"]["bm25_score"] for v in pool.values() if "bm25" in v]
    dz = dict(zip([k for k,v in pool.items() if "dense" in v], z(d_scores)))
    bz = dict(zip([k for k,v in pool.items() if "bm25" in v], z(b_scores)))


    fused = []
    for key, v in pool.items():
        d = (dz.get(key, 0.0))
        b = (bz.get(key, 0.0))
        item = v.get("dense") or v.get("bm25")
        item = item.copy()
        item["fusion_score"] = float(d + b)
        fused.append(item)


    fused.sort(key=lambda x: x["fusion_score"], reverse=True)
    return fused[:k]


FUSERS = {
    "reciprocal_rank_fusion": reciprocal_rank_fusion,
    "sum_zscore": sum_zscore,
}