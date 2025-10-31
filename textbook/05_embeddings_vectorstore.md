# Chapter 5 — Meaning as Geometry: Embeddings & Vector Search

- First intuition
  - Embeddings place sentences as points in a high‑dimensional space; similar meaning → nearby points.
  - Vector search is a fast “nearest neighbors” lookup in that space.

- Choosing a model
  - `BAAI/bge-base-en-v1.5` balances quality and speed; strong default for English semantic search.
  - Smaller models (e.g., MiniLM) are quicker but less faithful; larger models may improve recall at GPU cost.

- The runner
  - `get_embedder(cfg)`: initializes local Sentence‑Transformers or an HTTP embeddings client. (Selects backend + device + batch sizing.)
  - Normalization helpers (`_l2_normalize`, `_as_float32`) standardize vectors and match Chroma’s data requirements. (Stable math.)

- The store
  - `VectorStore`: wraps Chroma’s persistent client; handles add/query, keeps metadata, exposes a simple `search` API. (Convenient façade.)
  - Distances → similarity: cosine distance becomes 1‑distance, making scores intuitive.
  - Persistent path: `data/chroma/` can be deleted when switching embedding dimension; re‑ingest rebuilds cleanly.

- Metrics matter
  - Cosine usually pairs well with BGE/GTE; inner product works too; L2 is classic for normalized vectors.
  - Pick once, monitor retrieval stats, revisit only if evaluation suggests.

- Failure is information
  - “Expected 768, got 384” means you changed embedding models without re‑indexing—wipe the store, re‑ingest.
