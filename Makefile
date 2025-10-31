# Makefile — Phase 1 Local Assistant / RAG Brain
# Run: make help

PY := python
PKG := app
CFG := configs/rag.yaml

.PHONY: help
help:
	@echo "Available commands:"
	@echo "  make init      → Create data folders and placeholder README"
	@echo "  make ingest    → Run ingestion pipeline"
	@echo "  make retrieve  → Test retrieval with a sample query"
	@echo "  make answer    → Ask the RAG system a question"
	@echo "  make clean     → Remove caches and pyc files"

.PHONY: init
init:
	mkdir -p data/raw data/chroma docs logs outputs
	[ -f data/raw/README.md ] || echo "Put your .md/.pdf/.srt files here." > data/raw/README.md

.PHONY: ingest
ingest:
	$(PY) -m $(PKG).ingest --config $(CFG)

.PHONY: retrieve
retrieve:
	$(PY) -m $(PKG).retrieve --config $(CFG) --query "test query" --top-k 5

.PHONY: answer
answer:
	PYTHONPATH=$(PWD) $(PY) app/rag_answer.py "In 5 bullets, what are the core ideas of accountability leadership? Include brief citations."

.PHONY: clean
clean:
	find . -name "*.py[co]" -delete
	find . -name __pycache__ -type d -exec rm -rf {} +
