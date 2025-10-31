from __future__ import annotations

import json

import pytest

from app import rag_answer as rag_answer_module


class DummyVectorStore:
    def __init__(self):
        pass


def test_answer_query_abstains_on_empty_context(monkeypatch, base_config):
    def fake_retrieve(query, cfg, vs):
        return {
            "context": "",
            "citations": [],
            "stats": {"selected": 0, "requested": 3, "avg_sim": 0.0, "weak": True},
        }

    monkeypatch.setattr(rag_answer_module, "retrieve", fake_retrieve)
    monkeypatch.setattr(rag_answer_module, "VectorStore", lambda cfg: DummyVectorStore())
    monkeypatch.setattr(rag_answer_module, "rewrite", lambda q, cfg: q)

    result = rag_answer_module.answer_query("test", base_config, debug=False)
    assert result["answer"]["abstained"] is True
    assert result["answer"]["answer"] == ""
    assert result["answer"]["confidence"] == "low"


def test_answer_query_emits_structured_payload(monkeypatch, base_config):
    retrieval_payload = {
        "context": "### accountability:0 [doc]\nOwnership matters.",
        "citations": [
            {"source_id": "accountability", "chunk_index": 0, "rel_path": "doc"}
        ],
        "stats": {"selected": 1, "requested": 3, "avg_sim": 0.72, "weak": False},
    }

    def fake_retrieve(query, cfg, vs):
        return retrieval_payload

    def fake_model_call(**kwargs):
        return {
            "raw": {"choices": []},
            "text": json.dumps(
                {
                    "answer": "Ownership leads to clarity.",
                    "citations": [
                        {"source_id": "accountability", "chunk_index": 0, "rel_path": "doc"}
                    ],
                    "confidence": "medium",
                    "abstained": False,
                }
            ),
        }

    monkeypatch.setattr(rag_answer_module, "retrieve", fake_retrieve)
    monkeypatch.setattr(rag_answer_module, "VectorStore", lambda cfg: DummyVectorStore())
    monkeypatch.setattr(rag_answer_module, "rewrite", lambda q, cfg: q)
    monkeypatch.setattr(rag_answer_module, "_ask_model", fake_model_call)

    result = rag_answer_module.answer_query("test", base_config, debug=False)
    answer = result["answer"]
    assert answer["abstained"] is False
    assert answer["confidence"] == "high"  # avg_sim high -> high confidence label
    assert answer["citations"][0]["chunk_index"] == 0
