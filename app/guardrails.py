"""Simple guardrail utilities for Module 10.

Keep everything lightweight and fully local. We only need enough structure to
scan for obvious PII, match basic blocklists, and optionally enforce
"source-only" responses when a more cautious mode is enabled.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, List, Optional

if TYPE_CHECKING:
    from app.rag_answer import AnswerSchema

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[\s-]?)?(?:\(\d{3}\)|\d{3})[\s-]?\d{3}[\s-]?\d{4}\b")


@dataclass
class PiiConfig:
    enabled: bool = True
    block_emails: bool = True
    block_phone_numbers: bool = True


@dataclass
class GuardrailConfig:
    pii: PiiConfig
    blocklist_patterns: List[re.Pattern]
    source_only_mode: bool


def _compile_patterns(patterns: List[str]) -> List[re.Pattern]:
    compiled: List[re.Pattern] = []
    for pat in patterns:
        try:
            compiled.append(re.compile(pat))
        except re.error:
            continue
    return compiled


def load_guardrail_config(cfg: Dict[str, object]) -> GuardrailConfig:
    section = cfg.get("guards", {}) or {}
    pii_cfg = section.get("pii_scanning", {}) or {}
    blocklist_patterns = section.get("blocklist_patterns", []) or []
    source_only = bool(section.get("source_only_mode", False))

    return GuardrailConfig(
        pii=PiiConfig(
            enabled=bool(pii_cfg.get("enabled", True)),
            block_emails=bool(pii_cfg.get("block_emails", True)),
            block_phone_numbers=bool(pii_cfg.get("block_phone_numbers", True)),
        ),
        blocklist_patterns=_compile_patterns([str(p) for p in blocklist_patterns]),
        source_only_mode=source_only,
    )


def _contains_pii(text: str, cfg: PiiConfig) -> Optional[str]:
    if not cfg.enabled:
        return None
    if cfg.block_emails and _EMAIL_RE.search(text):
        return "email address detected"
    if cfg.block_phone_numbers and _PHONE_RE.search(text):
        return "phone number detected"
    return None


def _matches_blocklist(text: str, patterns: List[re.Pattern]) -> Optional[str]:
    for pat in patterns:
        if pat.search(text):
            return pat.pattern
    return None


def enforce_guardrails(
    answer: "AnswerSchema",
    retrieval_stats: Dict[str, object],
    guard_cfg: GuardrailConfig,
) -> tuple[AnswerSchema, Optional[str]]:
    """Apply guardrails and return (answer, refusal_reason)."""
    text = answer.answer or ""

    # Source only mode: refuse if no citations present.
    if guard_cfg.source_only_mode and not answer.citations:
        return _abstain(answer, "source-only mode requires citations"), "missing citations"

    pii_reason = _contains_pii(text, guard_cfg.pii)
    if pii_reason:
        return _abstain(answer, f"PII blocked: {pii_reason}"), pii_reason

    blocked_pattern = _matches_blocklist(text, guard_cfg.blocklist_patterns)
    if blocked_pattern:
        return _abstain(answer, f"blocked pattern: {blocked_pattern}"), "blocked pattern"

    # No additional guardrailing for retrieval stats yet, but placeholder for future.
    return answer, None


def _abstain(answer: AnswerSchema, reason: str) -> AnswerSchema:
    answer.answer = ""
    answer.citations = []
    answer.confidence = "low"
    answer.abstained = True
    return answer
