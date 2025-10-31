# Chapter 4 — Preparing the Ingredients: Ingestion & Chunking

- Why chunking matters
  - LLMs don’t “scan” entire libraries; they reason over a short context window.
  - Good chunking preserves meaning units (sections, lists, definitions) while limiting size.

- A chef’s analogy
  - You don’t serve a loaf—slice it. Slices should be bite‑sized, not crumbs.
  - Overlap is the butter between slices—keeps concepts flowing without duplication overload.

- The ingestion loop
  - `discover_files`: glob, dedupe, prepare for loaders. Ensures consistent ordering across runs. (Finds files deterministically.)
  - `load_document`: per‑type cleanup (.md/.txt pass through; .srt drops timestamps; .pdf extracts text). (Normalize sources.)
  - `chunk_text`: windowing + boundary hints; respects size/overlap from `ingestion.*`. (Produce clean, readable slices.)
  - Metadata: `doc_id`, `chunk_id`, `rel_path`, `created_at`—the provenance stamp every later stage trusts. (Traceability.)

- Deterministic IDs
  - Chunk IDs derive from order; deterministic IDs make upserts safe and prevent duplicates.
  - Textual changes should lead to predictable insertions/removals rather than wholesale reshuffles.

- Two caches are better than one
  - Vector DB holds embeddings for semantic search.
  - JSONL cache feeds BM25 lexical search without re‑ingesting files.

- Practical tips
  - Increase chunk size for narrative sections; decrease for dense lists.
  - Keep overlap modest (e.g., 40–120 chars) unless cross‑references span paragraphs.
  - Re‑ingest after big content updates; your librarian needs a fresh map.
