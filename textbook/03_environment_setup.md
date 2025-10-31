# Chapter 3 — Your Workshop: Environment & Hygiene

- The buildbench
  - Create a virtual environment: `uv venv .venv-production` and activate it.
  - Install once: `uv pip install -r requirements.txt`; tests prove the workshop is ready.

- The control panel
  - `.env` is the cockpit: set `VLLM_BASE_URL`, `EMBED_MODEL_ID`, `RAG_CHAT_MODEL`, `PROJECT_ROOT`.
  - `load_yaml_with_env` loads knobs, expands `${VAR}`, supports `${VAR:-default}`—missing requirements fail loudly.

- The choreography
  - `make ingest` → librarian fills the shelves.
  - `make answer` or UI `/ask` → writer answers with citations.
  - `make eval` → quality gate; change knobs, measure again.
  - `make serve` → human‑friendly playground for demos.

- Paper trail
  - `phase1_notes/` holds playbooks and policy notes; you should update them whenever decisions change.
  - `textbook/` (this book) explains the why so the next engineer doesn’t rediscover it the hard way.

- Clean habits
  - Run `make test` before and after big changes; tests are your safety rope.
  - Keep configs deterministic; avoid “hidden” environment effects except via `.env`.
  - Prefer failing fast to silently doing the wrong thing.

