# Chapter 12 — Glossary & Where To Go Next

- RAG
  - Retrieval‑Augmented Generation: generation constrained by fetched context and policies.
- Embedding
  - Fixed‑length vector encoding meaning; proximity indicates semantic similarity.
- Vector store
  - Database for embeddings + metadata; supports similarity queries and filters.
- vLLM
  - High‑throughput inference server offering OpenAI‑compatible APIs for local models.
- Guardrail
  - Policy gate that can abstain or sanitize before returning answers.
- Hit rate
  - Fraction of answerable cases correctly answered; your primary quality KPI.
- Abstain
  - Explicit refusal when evidence is weak or answering violates policy.
- Cache
  - Short‑term memory to accelerate repeated retrieval or generation without re‑computing.
- FastAPI
  - Lightweight web framework for Python services; perfect for thin gateways.

Next steps
- Module 9 (voice): speech in/out loop for hands‑free querying.
- Containers: Dockerize for wider distribution and team parity.
- Scaling: shared cache, multi‑process vLLM, async API calls.
- Models: experiment with instruct, tool‑use, and small‑model fallbacks.
- Observability: Prometheus metrics, dashboards for hit rate/latency trends.

