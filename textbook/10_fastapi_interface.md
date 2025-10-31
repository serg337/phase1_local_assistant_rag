# Chapter 10 — A Thin Doorway: API & UI

- Philosophy
  - The interface should be boring. Boring is maintainable. Boring scales.
  - Keep the smarts in the pipeline; let the API pass through requests and policies.

- Endpoints
  - `/ask`: question in → JSON answer out. Includes timings and guardrail flags.
  - `/ingest`: rebuild index when documents change; invalidates caches so results are fresh.
  - `/health`: uptime check; useful for scripts and UIs.
  - `/` (HTML): a tiny playground with a textarea and a button. Enough to demo and debug.

- Operational notes
  - Port 8000 for FastAPI; port 8001 for vLLM. Never collide them.
  - Read `VLLM_BASE_URL` from `.env`; don’t hardcode endpoints in the server.

- User experience
  - Response shows human-friendly text plus raw JSON for inspection.
  - Toggle rewrite in the UI if the LLM isn’t reachable or you want a direct retrieval test.

- Extensibility
  - A Gradio or React app can call `/ask` the same way. No need to fork the pipeline.
  - Add rate limits/auth only when exposing beyond localhost.
