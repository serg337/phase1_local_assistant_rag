from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from app.config_loader import load_yaml_with_env
from app.rag_answer import answer_query
from app.store import VectorStore

from .dataset import EvalCase, load_cases
from .metrics import CaseEval, aggregate_metrics, confusion_matrix, evaluate_case


def _default_paths() -> dict[str, Path]:
    root = Path("phase1_eval")
    return {
        "json": root / "latest_eval.json",
        "markdown": root / "eval_report.md",
    }


def _render_cases_table(results: List[CaseEval]) -> str:
    headers = [
        "Case",
        "Hit?",
        "Term %",
        "Citation",
        "Abstained",
        "Latency (s)",
        "Matched",
        "Extra",
    ]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]

    for res in results:
        term_pct = f"{res.term_coverage * 100:.0f}%" if res.case.expected_terms else "—"
        line = [
            res.case.case_id,
            "✅" if res.hit else "✖️",
            term_pct,
            "✅" if res.citation_hit else ("—" if not res.case.expected_sources else "✖️"),
            "✅" if res.abstained else "✖️",
            f"{res.latency_s:.2f}",
            ", ".join(res.matched_sources) or "—",
            ", ".join(res.extra_sources) or "—",
        ]
        lines.append("| " + " | ".join(line) + " |")
    return "\n".join(lines)


def _render_confusion_matrix(matrix: Dict[str, int]) -> str:
    tp = matrix.get("tp", 0)
    fn = matrix.get("fn", 0)
    tn = matrix.get("tn", 0)
    fp = matrix.get("fp", 0)
    lines = [
        "|                | Model Abstained | Model Answered |",
        "| -------------- | ---------------- | --------------- |",
        f"| **Should Abstain** | {tp} | {fn} |",
        f"| **Should Answer**  | {fp} | {tn} |",
    ]
    return "\n".join(lines)


def _write_markdown(report_path: Path, metrics_summary: Dict[str, float], matrix: Dict[str, int], results: List[CaseEval]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# Module 8 Evaluation Report",
        "",
        f"_Run at: {ts}_",
        "",
        "## Metric Snapshots",
        "",
        f"- **Hit rate:** {metrics_summary.get('hit_rate', 0.0) * 100:.1f}% (answerable questions answered well)",
        f"- **Citation accuracy:** {metrics_summary.get('citation_accuracy', 0.0) * 100:.1f}% (answers with at least one correct source)",
        f"- **Abstain rate:** {metrics_summary.get('abstain_rate', 0.0) * 100:.1f}% of total prompts",
        f"- **Average latency:** {metrics_summary.get('avg_latency_s', 0.0):.2f}s",
        "",
        "## Confusion Matrix (Expected vs. Model Behaviour)",
        "",
        _render_confusion_matrix(matrix),
        "",
        "## Case-by-Case Highlights",
        "",
        _render_cases_table(results),
        "",
        "### Hints for Tweaking",
        "",
        "- A red ✖️ under **Hit?** means expected terms were missing or the answer abstained unexpectedly.",
        "- \"Extra\" sources show citations that didn't match the expected docs. If they look legit, consider updating the QA set.",
        "- High latency? Check vLLM load or trim context length.",
    ]
    report_path.write_text("\n".join(lines), encoding="utf-8")


def _write_json(json_path: Path, payload: Dict[str, object]) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def run_evaluation(cfg_path: str, qa_path: str, json_out: Path, md_out: Path) -> Dict[str, object]:
    cfg = load_yaml_with_env(cfg_path)
    cases = load_cases(qa_path)
    store = VectorStore(cfg)

    results: List[CaseEval] = []
    raw_cases: List[Dict[str, object]] = []

    for case in cases:
        start = time.perf_counter()
        answer_payload = answer_query(case.question, cfg, store, debug=False)
        latency = time.perf_counter() - start

        case_eval = evaluate_case(case, answer_payload, latency)
        results.append(case_eval)
        raw_cases.append(
            {
                "case_id": case.case_id,
                "question": case.question,
                "ideal_answer": case.ideal_answer,
                "expected_sources": list(case.expected_sources),
                "must_abstain": case.must_abstain,
                "answer": answer_payload.get("answer"),
                "retrieval": answer_payload.get("retrieval"),
                "metrics": {
                    "hit": case_eval.hit,
                    "term_coverage": case_eval.term_coverage,
                    "citation_hit": case_eval.citation_hit,
                    "abstained": case_eval.abstained,
                    "latency_s": case_eval.latency_s,
                    "matched_sources": list(case_eval.matched_sources),
                    "extra_sources": list(case_eval.extra_sources),
                },
            }
        )

    summary = aggregate_metrics(results)
    matrix = confusion_matrix(results)

    payload = {
        "summary": summary,
        "confusion_matrix": matrix,
        "cases": raw_cases,
    }

    _write_json(json_out, payload)
    _write_markdown(md_out, summary, matrix, results)

    return payload


def main() -> int:
    paths = _default_paths()
    ap = argparse.ArgumentParser(description="Run Module 8 evaluation against the QA set.")
    ap.add_argument("--config", "-c", default="configs/rag.yaml", help="Path to the RAG config.")
    ap.add_argument("--qa-set", "-q", default="data/eval/qa_set.yaml", help="Path to the QA YAML file.")
    ap.add_argument("--json-out", default=str(paths["json"]), help="Where to write the raw evaluation JSON.")
    ap.add_argument("--report-out", default=str(paths["markdown"]), help="Where to write the Markdown summary.")
    args = ap.parse_args()

    run_evaluation(args.config, args.qa_set, Path(args.json_out), Path(args.report_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
