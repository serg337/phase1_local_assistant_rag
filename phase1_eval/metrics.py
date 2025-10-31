from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence

from .dataset import EvalCase


def _normalise_text(text: str) -> str:
    return text.lower().strip()


def _term_coverage(answer_text: str, expected_terms: Sequence[str]) -> float:
    if not expected_terms:
        return 0.0
    answer_lower = _normalise_text(answer_text)
    hits = sum(1 for term in expected_terms if term in answer_lower)
    return hits / len(expected_terms)


def _match_sources(citations: Sequence[Dict[str, object]], expected_sources: Sequence[str]) -> tuple[list[str], list[str]]:
    expected = set(expected_sources)
    matched: list[str] = []
    extras: list[str] = []
    for cite in citations:
        src = cite.get("source_id")
        if not isinstance(src, str):
            continue
        if expected and src in expected:
            if src not in matched:
                matched.append(src)
        else:
            if src not in extras:
                extras.append(src)
    return matched, extras


@dataclass
class CaseEval:
    case: EvalCase
    abstained: bool
    latency_s: float
    term_coverage: float
    citation_hit: bool
    matched_sources: Sequence[str]
    extra_sources: Sequence[str]

    @property
    def expected_abstain(self) -> bool:
        return self.case.must_abstain

    @property
    def hit(self) -> bool:
        if self.case.must_abstain:
            return self.abstained
        return (not self.abstained) and self.term_coverage >= 0.6


def evaluate_case(case: EvalCase, answer_payload: Dict[str, object], latency_s: float) -> CaseEval:
    answer_block = answer_payload.get("answer", {})
    if not isinstance(answer_block, dict):
        answer_block = {}

    answer_text = str(answer_block.get("answer", "") or "")
    abstained = bool(answer_block.get("abstained", False))
    citations = answer_block.get("citations") or []
    if not isinstance(citations, list):
        citations = []

    coverage = _term_coverage(answer_text, case.expected_terms)
    matched, extras = _match_sources(citations, case.expected_sources)
    if case.expected_sources:
        citation_hit = bool(matched)
    else:
        citation_hit = len(extras) == 0

    return CaseEval(
        case=case,
        abstained=abstained,
        latency_s=latency_s,
        term_coverage=coverage,
        citation_hit=citation_hit,
        matched_sources=matched,
        extra_sources=extras,
    )


def aggregate_metrics(results: Sequence[CaseEval]) -> Dict[str, float]:
    total = len(results)
    if total == 0:
        return {}

    hits = sum(1 for r in results if r.hit and not r.case.must_abstain)
    expected_answer_cases = sum(1 for r in results if not r.case.must_abstain)
    citation_hits = sum(1 for r in results if r.citation_hit and not r.abstained)
    answered_cases = sum(1 for r in results if not r.abstained)
    abstains = sum(1 for r in results if r.abstained)
    latency_avg = sum(r.latency_s for r in results) / total

    return {
        "hit_rate": hits / expected_answer_cases if expected_answer_cases else 0.0,
        "citation_accuracy": citation_hits / answered_cases if answered_cases else 0.0,
        "abstain_rate": abstains / total,
        "avg_latency_s": latency_avg,
    }


def confusion_matrix(results: Sequence[CaseEval]) -> Dict[str, int]:
    tp = sum(1 for r in results if r.case.must_abstain and r.abstained)
    fn = sum(1 for r in results if r.case.must_abstain and not r.abstained)
    tn = sum(1 for r in results if not r.case.must_abstain and not r.abstained)
    fp = sum(1 for r in results if not r.case.must_abstain and r.abstained)
    return {"tp": tp, "fn": fn, "tn": tn, "fp": fp}
