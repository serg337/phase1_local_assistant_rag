# Phase 1 — Local Assistant / RAG Brain

This repo tracks Modules 0.5 through 8 of the Phase 1 roadmap. The current
state includes:

- ingestion → embeddings → Chroma persistence
- hybrid retrieval with confidence guardrails
- structured answering via a local vLLM server + guardrails/PII checks
- operator notes + notebook so you can tune everything without digging into
the code
- optional FastAPI shim for local UI experiments

## Quickstart

```bash
uv venv .venv-production
source .venv-production/bin/activate
uv pip install -r requirements.txt

# bring vLLM online in another terminal (example below), then:
#   vllm serve --model your-chat-model --host 127.0.0.1 --port 8001
export VLLM_BASE_URL="http://127.0.0.1:8001"
export EMBED_MODEL_ID="BAAI/bge-base-en-v1.5"
uv run --active python -m app.ingest --config configs/rag.yaml
uv run --active python -m app.rag_answer "What are the pillars of accountability leadership?" --debug
uv run --active python -m phase1_eval.run_eval  # Module 8 scorecard
```

## Environment

Key defaults live in `.env`:

- `RAG_CHAT_MODEL` — reused for rewrite + answering requests
- `EMBED_MODEL_ID` — sentence-transformers model for chunk embeddings
- `VLLM_BASE_URL` — default http://127.0.0.1:8001 (keep separate from FastAPI port)
- `PROJECT_ROOT`, `DATA_RAW`, `CHROMA_DIR` — paths used across configs
- Recommend: `EMBED_MODEL_ID=BAAI/bge-base-en-v1.5` and install `FlagEmbedding` for reranking.

`app.config_loader.load_yaml_with_env` loads `.env` automatically, so you only
need to source the virtualenv before running the CLI or notebooks.

## Notebooks & Notes

- `notebooks/retrieval_sandbox.ipynb` — hobbyist-friendly retrieval playground
- `phase1_notes/retrieval_playbook.md` — Module 6 walkthrough
- `phase1_notes/security_policy.md` — guardrails & privacy tips
- `phase1_notes/eval_playbook.md` — Module 8 evaluation guide
- `phase1_notes/perf_notes.md` — Module 12 caching/perf cheat sheet
- `phase1_notes.md` — quick index for where everything lives

## Tests & Tooling

```bash
make test   # run lint + pytest (calls python -m pytest under the hood)
make lint   # ruff + black (check mode)
make eval   # generate the Module 8 evaluation report
make serve  # launch FastAPI wrapper on http://127.0.0.1:8000
```

### Targets

- `make ingest` — pipeline ingest run
- `make retrieve` — quick retrieval preview (uses defaults)
- `make answer` — ask the assistant via CLI prompt
- `make eval` — run the Module 8 evaluation flow
- `make serve` — start the FastAPI server (Module 11). Visit http://127.0.0.1:8000 for the built-in playground (ensure VLLM listens on a different port, default 8001).

## Golden Tests

- `tests/test_retrieve.py` — hybrid fusion + weak-signal heuristics
- `tests/test_answering.py` — JSON schema validation and refusal logic
- `tests/test_guardrails.py` — blocklist/PII guardrail coverage
- `tests/test_server.py` — FastAPI endpoints stay honest
- `tests/test_eval_metrics.py` — evaluation scoring sanity checks

The fixtures under `tests/data/mini_corpus/` provide a miniature corpus so the
suite stays fast and deterministic.

## Next Steps

- Stress-test Module 8 metrics with bigger question sets
- Tighten refusal analytics and logging for operator dashboards
- Package a tiny FastAPI shim for local UI experiments
