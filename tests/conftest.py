from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(autouse=True)
def set_env_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Provide sane env defaults for tests."""
    monkeypatch.setenv("RAG_CHAT_MODEL", "test-chat-model")
    monkeypatch.setenv("PROJECT_ROOT", "/tmp/project-root")
    monkeypatch.setenv("EMBED_MODEL_ID", "BAAI/bge-base-en-v1.5")


@pytest.fixture
def base_config() -> Dict[str, Dict]:
    return {
        "retrieval": {
            "top_k": 3,
            "context": {
                "ordering": "score_desc",
                "separator": "\n---\n",
                "header_template": "### {doc_id}:{chunk_id} [{source}]",
                "max_tokens": 200,
            },
            "min_similarity": 0.4,
            "min_avg_topk_similarity": 0.45,
            "hybrid": {"enabled": True, "dense_k": 4, "bm25_k": 6, "fuse": "reciprocal_rank_fusion"},
            "where": {},
        },
        "guards": {
            "pii_scanning": {"enabled": True, "block_emails": True, "block_phone_numbers": True},
            "blocklist_patterns": ["(?i)password"],
            "source_only_mode": False,
        },
        "answer": {
            "model": os.getenv("RAG_CHAT_MODEL", "test-chat-model"),
            "max_tokens": 128,
            "temperature": 0.2,
            "prompt": {
                "system": "You are a dry run model.",
                "separator": "\n---\n",
                "header_template": "### {doc_id}:{chunk_id} [{source}]",
            },
            "confidence": {
                "method": "score_based",
                "thresholds": {"high": 0.7, "medium": 0.5},
            },
        },
        "query_rewrite": {"enabled": False},
        "store": {"distance": "cosine"},
    }
