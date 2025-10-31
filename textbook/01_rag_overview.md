# Chapter 1 — Retrieval‑Augmented Generation, Explained

- A memorable analogy
  - RAG is a two‑person team: a librarian and a writer.
  - The librarian fetches the best passages from your shelf. The writer composes an answer using only those passages.
  - If the librarian finds nothing useful, the writer politely declines instead of guessing.

- Why RAG exists
  - LLMs are astonishing pattern matchers, not fact databases.
  - Grounding generation in your documents provides currency (updates quickly), control (what’s trusted), and citations (why to believe).

- What RAG includes
  - Ingestion & chunking: turn messy files into clean, indexable pieces.
  - Embeddings & vector search: map meanings into a geometric space for quick lookups.
  - Hybrid retrieval: blend semantic and lexical signals to avoid blind spots.
  - Prompted answering: constrain the model to a contract (“return this JSON”) and to provided context.
  - Guardrails: refuse unsafe or unsourced answers.
  - Evaluation: measure quality so tuning isn’t vibecraft.
  - Interface: a simple API and UI for humans and scripts.

- Key benefits
  - Traceability: answers with citations that point into your files.
  - Update speed: add/modify docs and re‑ingest—no fine‑tuning required.
  - Model flexibility: swap the generator without rebuilding your corpus.

- Where this breaks without discipline
  - Thin or noisy context: the writer has nothing good to cite.
  - Stale embeddings: the librarian searches an old index.
  - Over‑creative prompts: the writer invents where it should abstain.
  - Hidden drift: new config “works” but silently degrades hit‑rate; evaluation catches it.

- The Phase‑1 contract
  - Answer only from retrieved context.
  - Return strict JSON with answer/citations/confidence/abstained.
  - Prefer abstention over guessing. Log why.

