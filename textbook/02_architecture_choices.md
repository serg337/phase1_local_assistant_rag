# Chapter 2 — Architecture Decisions that Age Well

- Constraint‑driven stack
  - Goals: privacy, explainability, quick iteration, one machine to start.
  - Fit: Python orchestration, vLLM inference, ChromaDB persistence, FastAPI wrapper. Few moving parts, strong leverage.

- Local‑first posture
  - You own the data; you own the compute. No data leaves your box.
  - Latency and quotas are self‑inflicted, not vendor‑inflicted.

- Why not a framework yet
  - Handwritten pipeline = fewer layers to debug, simpler failure boundaries.
  - You learn retrieval deeply before delegating to abstractions.

- When frameworks earn their keep
  - You need chains/tools/routers, multi‑agent orchestration, multi‑tenant deployments.
  - You want observability plugins and vector DB integrations out of the box.

- Docker, later
  - Containers shine when you share binaries with others or deploy to servers.
  - Premature containerization slows iteration; Phase 1 optimizes learning speed.

- A single source of truth
  - `configs/rag.yaml` + `.env` → all knobs. Changing behavior means changing configuration, not code.
  - `load_yaml_with_env` enforces explicitness—missing vars fail fast.

- Earned simplicity
  - Makefile commands encode how to run the system, so there’s one right way to press buttons.
  - Tests guard contracts; documentation explains why choices were made, not only how.

