# Phase 1 Notes — Hobbyist Log

This is the backyard changelog for the project. Each module gets a quick primer
and pointers to the deeper playbooks.

## Module 6 — Retrieval Tune-Up
- Notes: `phase1_notes/retrieval_playbook.md`
- Playground: `notebooks/retrieval_sandbox.ipynb`
- Mental model: decide which knobs (k, similarity floors, ordering) to twist
  before ever touching prompts.

## Module 7 — Answer Loop & Prompts
- Shared prompts live in `app/prompts.py`.
- Structured answer flow is in `app/rag_answer.py`.
- Tests under `tests/test_answering.py` make sure JSON output stays honest.

## Module 8 — Evaluation Garage
- Eval playbook: `phase1_notes/eval_playbook.md`
- QA set: `data/eval/qa_set.yaml` (12 hand-crafted questions).
- Runner: `uv run --active python -m phase1_eval.run_eval`
- Output: JSON + Markdown under `phase1_eval/`

## Module 10 — Guardrails & Privacy
- Guardrail config lives in `configs/rag.yaml` under `guards.*`.
- Implementation: `app/guardrails.py` wired into `app/rag_answer.py`.
- Notes: `phase1_notes/security_policy.md` for blocklist/PII reminders.

## Module 11 — Tiny Local API
- FastAPI server: `app/server.py` (docs in `docs/api.md`).
- Launch with `uv run --active uvicorn app.server:app --reload`.
- Hit `/ask` and `/ingest` for quick demos.

## Module 12 — Caching & Perf
- Caches: toggles live in `configs/rag.yaml` → `performance.cache`.
- Retrieval and answer caches managed by `app/cache.py`.
- Notes + workflow: `phase1_notes/perf_notes.md`.

Feel free to scribble more tips here as the project grows. The goal is to keep
it friendly enough that Future You can jump back in without rebuilding context
from scratch.
