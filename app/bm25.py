from __future__ import annotations
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
import re

_token = re.compile(r"\w+")


def _tokenize(text: str) -> List[str]:
    return _token.findall(text.lower())


class BM25Index:
    def __init__(self, docs: List[Dict[str, Any]]):
        # docs: [{"doc_id": str, "chunk_id": str, "text": str, "metadata": {...}}]
        self.docs = docs
        self.corpus_tokens = [_tokenize(d["text"]) for d in docs]
        self.engine = BM25Okapi(self.corpus_tokens)

    def search(self, query: str, k: int = 10) -> List[Dict[str, Any]]:
        qtok = _tokenize(query)
        scores = self.engine.get_scores(qtok)
        ranked = sorted(zip(range(len(self.docs)), scores), key=lambda x: x[1], reverse=True)[:k]
        out = []
        for idx, sc in ranked:
            d = self.docs[idx].copy()
            d["bm25_score"] = float(sc)
            out.append(d)
        return out