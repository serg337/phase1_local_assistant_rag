# Makefile — Phase 1 Local Assistant / RAG Brain
# Run: make help

PY := python
UV := uv
UV_RUN := $(UV) run --active
PKG := app
CFG := configs/rag.yaml

.PHONY: help
help:
	@echo "Available commands:"
	@echo "  make init      → Create data folders and placeholder README"
	@echo "  make ingest    → Run ingestion pipeline"
	@echo "  make retrieve  → Test retrieval with a sample query"
	@echo "  make answer    → Ask the RAG system a question"
	@echo "  make eval      → Run Module 8 evaluation report"
	@echo "  make serve     → Launch FastAPI server locally"
	@echo "  make lint      → Ruff + Black checks"
	@echo "  make fmt       → Auto-format with Ruff+Black"
	@echo "  make test      → Run pytest"
	@echo "  make clean     → Remove caches and pyc files"

.PHONY: init
init:
	mkdir -p data/raw data/chroma docs logs outputs
	[ -f data/raw/README.md ] || echo "Put your .md/.pdf/.srt files here." > data/raw/README.md

.PHONY: ingest
ingest:
	$(UV_RUN) $(PY) -m $(PKG).ingest --config $(CFG)

.PHONY: retrieve
retrieve:
	$(UV_RUN) $(PY) -m $(PKG).retrieve --config $(CFG) --query "test query" --top-k 5 --debug

.PHONY: answer
answer:
	$(UV_RUN) $(PY) -m $(PKG).rag_answer "In 5 bullets, what are the core ideas of accountability leadership? Include brief citations." --debug

.PHONY: serve
serve:
	$(UV_RUN) uvicorn app.server:app --reload

.PHONY: eval
eval:
	$(UV_RUN) $(PY) -m phase1_eval.run_eval

.PHONY: lint
lint:
	$(UV_RUN) ruff check .
	$(UV_RUN) black --check .

.PHONY: fmt
fmt:
	$(UV_RUN) ruff check --select I --fix .
	$(UV_RUN) black .

.PHONY: test
test:
	$(UV_RUN) $(PY) -m pytest -q

.PHONY: clean
clean:
	find . -name "*.py[co]" -delete
	find . -name __pycache__ -type d -exec rm -rf {} +
