from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence

import yaml


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    question: str
    ideal_answer: str
    expected_terms: Sequence[str]
    expected_sources: Sequence[str]
    must_abstain: bool = False


def _normalise_case(raw: dict, index: int) -> EvalCase:
    case_id = raw.get("id") or f"case_{index:02d}"
    question = raw.get("question") or raw.get("q")
    if not question:
        raise ValueError(f"Eval case {case_id} is missing a question.")

    ideal_answer = raw.get("ideal_answer") or raw.get("answer") or ""
    expected_terms = tuple(term.lower() for term in raw.get("expected_terms", []))
    expected_sources = tuple(raw.get("expected_sources", raw.get("expect_doc_ids", [])))
    must_abstain = bool(raw.get("must_abstain", False))

    return EvalCase(
        case_id=case_id,
        question=question,
        ideal_answer=ideal_answer,
        expected_terms=expected_terms,
        expected_sources=expected_sources,
        must_abstain=must_abstain,
    )


def load_cases(path: str | Path) -> List[EvalCase]:
    fp = Path(path)
    if not fp.exists():
        raise FileNotFoundError(f"QA set not found: {fp}")

    with fp.open("r", encoding="utf-8") as f:
        raw_items = yaml.safe_load(f) or []

    return [_normalise_case(item, idx) for idx, item in enumerate(raw_items, start=1)]
