# app/rerank.py
from __future__ import annotations
from typing import List, Dict, Any, Optional
import os

try:
    from FlagEmbedding import BGEM3Reranker as _RerankerCls  # newer API on some versions
    _DEFAULT_MODEL = "BAAI/bge-m3"  # if not available in your install, we'll switch below
    _IMPL = "bge-m3"
except ImportError:
    try:
        from FlagEmbedding import FlagReranker as _RerankerCls  # widely available
        _DEFAULT_MODEL = "BAAI/bge-reranker-base"
        _IMPL = "flag-reranker"
    except ImportError:
        # If both imports fail, use the mock implementation
        try:
            from .mock_flagembedding import BGEM3Reranker, FlagReranker  # Import from local module
            if os.getenv("USE_BGEM3", "false").lower() in {"1", "true", "yes"}:
                _RerankerCls = BGEM3Reranker
                _DEFAULT_MODEL = "BAAI/bge-m3"
                _IMPL = "bge-m3-mock"
            else:
                _RerankerCls = FlagReranker
                _DEFAULT_MODEL = "BAAI/bge-reranker-base"
                _IMPL = "flag-reranker-mock"
        except ImportError:
            # If everything fails, disable reranking
            _RerankerCls = None  # type: ignore
            _DEFAULT_MODEL = None
            _IMPL = "none"


class Reranker:
    """
    Thin wrapper around FlagEmbedding rerankers.
    - Prefers BGEM3Reranker if present, else FlagReranker.
    - Falls back to passthrough (keep order) when the library isn't available.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        device: Optional[str] = None,     # "cpu" or "cuda:0"
        use_fp16: Optional[bool] = None,  # bool -> faster on GPU
    ) -> None:
        self.impl = _IMPL
        self.model_name = model or os.getenv("RERANKER_MODEL") or _DEFAULT_MODEL

        # Resolve device / dtype prefs
        self.device = device or os.getenv("RERANKER_DEVICE", "cpu")
        if use_fp16 is None:
            env = os.getenv("RERANKER_FP16", "true").lower()
            use_fp16 = env in {"1", "true", "yes"}
        self.use_fp16 = use_fp16

        self.r = None
        if _RerankerCls is not None and self.model_name:
            try:
                # Some builds don't accept use_fp16; pass only when relevant
                # Most recent versions do accept it, so we try with it first, then fallback.
                try:
                    self.r = _RerankerCls(self.model_name, device=self.device, use_fp16=self.use_fp16)  # type: ignore[arg-type]
                except TypeError:
                    self.r = _RerankerCls(self.model_name, device=self.device)  # type: ignore[misc]
            except Exception as e:
                print(f"Error initializing reranker: {e}")
                if self.impl == "bge-m3":
                    # Switch to a widely available cross-encoder model
                    self.model_name = "BAAI/bge-reranker-base"
                    try:
                        # If we were on BGEM3Reranker, importing FlagReranker might help; else try to re-init
                        from FlagEmbedding import FlagReranker as _FR  # type: ignore
                        self.impl = "flag-reranker"
                        try:
                            self.r = _FR(self.model_name, device=self.device, use_fp16=self.use_fp16)
                        except TypeError:
                            self.r = _FR(self.model_name, device=self.device)
                    except Exception as e:
                        print(f"Error initializing fallback reranker: {e}")
                        self.r = None  # final fallback
        # else: library not available -> passthrough mode

    def apply(self, query: str, items: List[Dict[str, Any]], top_k: int) -> List[Dict[str, Any]]:
        """
        Rerank `items` (each must have a 'text' field) by relevance to `query`.
        Returns the top_k items with an added 'rerank_score' field (when available).
        Falls back to preserving original order if reranker isn't available.
        """
        if not items:
            return []

        top_k = max(0, min(top_k, len(items)))

        if self.r is None:
            # Library missing or failed to init -> keep order, trim
            print("Reranking not available. Keeping original order.")
            return items[:top_k]

        # FlagEmbedding expects list of [query, passage] pairs for compute_score
        pairs = [[query, it.get("text", "")] for it in items]
        try:
            scores = self.r.compute_score(pairs)  # list[float]
        except TypeError as e:
            print(f"Error using compute_score with pairs: {e}")
            # Some variants accept (query, docs) signature
            docs = [it.get("text", "") for it in items]
            try:
                scores = self.r.compute_score(query, docs)
            except Exception as e:
                print(f"Error using compute_score with query and docs: {e}")
                scores = [0.5] * len(docs)

        if not isinstance(scores, list):
            print("Unexpected type for scores; defaulting to 0.5")
            scores = [0.5] * len(items)

        for it, sc in zip(items, scores):
            it["rerank_score"] = float(sc)

        items.sort(key=lambda x: x.get("rerank_score", 0.0), reverse=True)
        return items[:top_k]