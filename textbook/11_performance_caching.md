# Chapter 11 — Making It Fast Without Fooling Yourself

- The three S’s of performance
  - Speed: caches, batching, reduced context.
  - Stability: consistent latency, predictable resource use.
  - Safety: don’t let speed bypass guardrails or correctness.

- Caching that helps
  - Retrieval cache: store context + stats per question/filters. (Eliminates duplicate vector queries.)
  - Answer cache: store final payload; skips LLM call for repeats. (Big GPU saver.)
  - Invalidation: after ingest, clear caches—new knowledge must appear immediately.

- Measuring what users feel
  - `retrieve_ms` and `answer_ms` are your perceived latency; optimize to get under a second when warm.
  - `tokens_per_sec` reflects LLM throughput; helpful for GPU sizing and budget conversations.

- Practical levers
  - Reduce context length → less generation time.
  - Increase batch size for embeddings → faster indexing.
  - Use reranker top_k sparingly → quality bump without huge cost.

- When to scale out
  - If QPS increases, consider a persistent cache (Redis) and a separate vLLM instance.
  - Keep the API stateless so adding replicas is trivial.
