from __future__ import annotations

from phase1_eval.dataset import EvalCase
from phase1_eval.metrics import aggregate_metrics, confusion_matrix, evaluate_case


def test_evaluate_case_hits_terms_and_citations():
    case = EvalCase(
        case_id="case-1",
        question="q",
        ideal_answer="",
        expected_terms=["clarity", "initiative"],
        expected_sources=["auftragnstaktik_mindset"],
    )
    payload = {
        "answer": {
            "answer": "Clarity of intent unlocks initiative across the team.",
            "citations": [
                {"source_id": "auftragnstaktik_mindset", "chunk_index": 0},
            ],
            "abstained": False,
        }
    }

    result = evaluate_case(case, payload, latency_s=1.2)

    assert result.hit is True
    assert result.citation_hit is True
    assert result.term_coverage == 1.0


def test_evaluate_case_handles_abstain():
    case = EvalCase(
        case_id="case-2",
        question="q",
        ideal_answer="",
        expected_terms=[],
        expected_sources=[],
        must_abstain=True,
    )
    payload = {
        "answer": {
            "answer": "",
            "citations": [],
            "abstained": True,
        }
    }

    result = evaluate_case(case, payload, latency_s=0.4)

    assert result.hit is True
    assert result.citation_hit is True
    assert result.abstained is True


def test_aggregate_and_confusion_matrix():
    cases = [
        EvalCase("c1", "", "", ["ownership"], ["accountability"], False),
        EvalCase("c2", "", "", [], [], True),
    ]
    payload_hit = {
        "answer": {
            "answer": "Ownership drives ownership.",
            "citations": [{"source_id": "accountability"}],
            "abstained": False,
        }
    }
    payload_abstain = {"answer": {"answer": "", "citations": [], "abstained": True}}

    res1 = evaluate_case(cases[0], payload_hit, 0.5)
    res2 = evaluate_case(cases[1], payload_abstain, 0.6)

    summary = aggregate_metrics([res1, res2])
    matrix = confusion_matrix([res1, res2])

    assert summary["hit_rate"] == 1.0
    assert summary["citation_accuracy"] == 1.0
    assert matrix == {"tp": 1, "fn": 0, "tn": 1, "fp": 0}
