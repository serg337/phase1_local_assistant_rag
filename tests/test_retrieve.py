from __future__ import annotations

from typing import Any, Dict, List

import pytest

from app import retrieve as retrieve_module


class DummyVectorStore:
    def __init__(self, hits: List[Dict[str, Any]]):
        self._hits = hits

    def search(self, query: str, k: int, where=None, where_document=None, metric=None):
        return self._hits[:k]


class DummyBM25Index:
    def __init__(self, hits: List[Dict[str, Any]]):
        self._hits = hits

    def search(self, query: str, k: int = 10) -> List[Dict[str, Any]]:
        return self._hits[:k]


@pytest.fixture
def dense_hits() -> List[Dict[str, Any]]:
    return [
        {
            "text": "Ownership first, blame last.",
            "metadata": {"doc_id": "z-accountability", "chunk_id": 0, "rel_path": "doc1.md"},
            "score": 0.52,
        },
        {
            "text": "Clear goals set the stage for responsibility.",
            "metadata": {"doc_id": "a-clarity", "chunk_id": 1, "rel_path": "doc2.md"},
            "score": 0.48,
        },
    ]


def test_retrieve_marks_weak_when_scores_below_floor(monkeypatch, base_config):
    low_hits = [
        {
            "text": "Loose advice",
            "metadata": {"doc_id": "misc", "chunk_id": 0, "rel_path": "misc.md"},
            "score": 0.05,
        }
    ]

    monkeypatch.setattr(retrieve_module, "VectorStore", lambda cfg: DummyVectorStore(low_hits))
    payload = retrieve_module.retrieve("test question", base_config)

    assert payload["stats"]["weak"] is True
    assert payload["context"] != ""


def test_retrieve_respects_ordering(monkeypatch, base_config, dense_hits):
    base_config.setdefault("retrieval", {}).setdefault("context", {})["ordering"] = "doc_id"
    # Force weak flag off for readability
    base_config["retrieval"]["min_similarity"] = 0.2
    base_config["retrieval"]["min_avg_topk_similarity"] = 0.2
    base_config["retrieval"]["hybrid"]["enabled"] = False

    monkeypatch.setattr(retrieve_module, "VectorStore", lambda cfg: DummyVectorStore(dense_hits))
    payload = retrieve_module.retrieve("pillars", base_config)

    assert payload["stats"]["weak"] is False
    assert payload["context"].startswith("### a-clarity:1")
    assert "### z-accountability:0" in payload["context"]
