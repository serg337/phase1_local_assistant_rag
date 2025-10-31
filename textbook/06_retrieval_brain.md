# Chapter 6 — The Librarian’s Craft: Retrieval Mechanics

- Why hybrid beats monoculture
  - Dense search is semantic; BM25 is literal. Together they catch synonyms and exact terms.
  - Fusion prevents “semantic tunnel vision” and “exact-match blindness”.

- Components in concert
  - `chroma_search`: semantic candidates with metadata filters. (Respect constraints; return score + metadata per hit.)
  - `BM25Index`: quick lexical ranking from JSONL cache. (Build once; reuse across queries.)
  - Fusion (`FUSERS`): RRF by default, z‑score alternative. (Merge lists robustly.)
  - Optional rerank: FlagEmbedding cross‑encoder to sharpen the top few.

- Decision knobs
  - `top_k`: answerable with 5–8 in many corpora; increase if topics are diverse.
  - `dense_k` / `bm25_k`: candidate pools; small increases can fix brittle cases.
  - `min_similarity` / `min_avg_topk_similarity`: abstention thresholds; raise to be conservative, lower to be talkative.

- Packing context
  - `_format_context`: orders by score (or doc/chunk), inserts headers, trims by a token budget proxy.
  - `_make_citations`: builds a clean list for the LLM to echo back into JSON.

- Operator’s loop
  - Use `python -m app.retrieve --debug` to preview selections and tune knobs.
  - Treat “weak=True” as a hint to review data quality, not just thresholds.
