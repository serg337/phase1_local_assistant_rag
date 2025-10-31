from __future__ import annotations

from app.guardrails import enforce_guardrails, load_guardrail_config
from app.rag_answer import AnswerSchema


def test_guardrail_blocks_pii(base_config):
    base_config.setdefault("guards", {})
    answer = AnswerSchema(answer="Reach me at test@example.com", citations=[], confidence="high", abstained=False)
    guard_cfg = load_guardrail_config(base_config)
    new_answer, reason = enforce_guardrails(answer, {}, guard_cfg)
    assert new_answer.abstained is True
    assert reason and "email" in reason


def test_guardrail_allows_clean_answer(base_config):
    answer = AnswerSchema(answer="Ownership drives clarity.", citations=[{"source_id": "accountability"}], confidence="medium", abstained=False)
    guard_cfg = load_guardrail_config(base_config)
    new_answer, reason = enforce_guardrails(answer, {}, guard_cfg)
    assert new_answer.abstained is False
    assert reason is None
