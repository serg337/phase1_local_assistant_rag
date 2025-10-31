# app/eval_bench.py
from __future__ import annotations
import yaml, json, pathlib, statistics as stats
from typing import List, Dict, Any
from app.config_loader import load_yaml_with_env  # Update this import
from app.query_rewrite import rewrite

EVAL_PATH = pathlib.Path("data/eval/qa_set.yaml")

def load_cases():
    with open(EVAL_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def run_case(q: str, expected_terms: List[str], cfg: Dict[str, Any]):
    q2 = rewrite(q, cfg)
    # get top-k chunks only (no generation)
    # chunks = retrieve(q2, cfg) # hook into your pipeline
    # score: fraction of expected_terms appearing in concatenated chunk texts
    # return {"recall@k": ..., "q": q, "q2": q2}

def main():
    cfg = load_yaml_with_env("configs/rag.yaml")  # Use the new config loader
    cases = load_cases()
    # run all cases, aggregate recall@k and %cases with >=1 citation from correct doc
    # print summary JSON

if __name__ == "__main__":
    main()