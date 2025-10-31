# PHASE 1 — LOCAL ASSISTANTS / RAG BRAINS

**Repo:** `phase1_local_assistant_rag`
**Goal:** Turn your local model into a private assistant that “knows your world” (RAG + voice loop + structured outputs).
**Stack bias:** Keep it slim (Python + vLLM + Chroma + plain HTTP). Defer Docker/LangChain unless justified (Module 0.5).

---

## MODULE 0.5 — Phase Setup & Scope (Do we need Docker/LangChain now?)

- 🔹 TL;DR & success criteria for Phase 1
- 🧭 Decision: when to use **Docker** (prod portability) and when to skip
- 🧭 Decision: when to use **LangChain/LlamaIndex** vs. handwritten pipeline
- 📦 Deliverable: `README_phase1.md` (scope, stack, env matrix)
- ✅ Checkpoint Quiz (go/no-go on Docker/LangChain)

## MODULE 1 — RAG Mental Model (Operator Grade)

- 🧠 What RAG is (and isn’t) — retrieve→compose→answer
- 🧩 Chunking strategies (semantic vs. fixed windows; overlap)
- 🧩 Embeddings overview (local options & trade-offs)
- 🧩 Retrieval modes (k-NN, MMR, hybrid lexical+vector)
- 💻 Micro-Exercise: annotate a doc set with “answerable/not” tags
- 📦 Deliverable: `phase1_notes/mental_model_rag.md`
  icro-Exercise: `/ask` + `/ingest` endpoints
- 📦 Deliverable: `app/server.py` (optional), `docs/api.md`

## MODULE 12 — Performance, Caching & Cost (Time) Control

- ⚙️ Retrieval caching, prompt caching, answer caching (keying rules)
- 🚀 Batch vs. single, streaming vs. non-streaming
- 📈 Record tokens/sec, latency; compare embedding sizes
- 💻 Micro-Exercise: enable cache → measure hit/miss benefits
- 📦 Deliverable: `phase1_notes/perf_notes.md`

## MODULE 13 — Operate It Like a Service (Monetizable)

- 🧾 Offer design: “Private Content Brain” package & SLA
- 🛠️ SOPs for updates, re-ingest, model swaps
- 💶 Pricing templates (setup + monthly retainer)
- 💻 Micro-Exercise: create a one-pager offer
- 📦 Deliverable: `offer_onepager_phase1.md`

## MODULE 14 — Extension Points & Roadmap (What’s Next)

- 🧭 When to introduce Docker (client installs, portability)
- 🧭 When to add LangChain/LlamaIndex (if/when complexity spikes)
- 🧠 Routing to specialized prompts/models (preview of Phase 2)
- 📦 Deliverable: `phase1_notes/roadmap.md`

---

## MODULE 2 — Project Skeleton & Repo Hygiene

- 🗂️ File/folder scaffold for `phase1_local_assistant_rag/`
- 🔧 Env setup (prod vs. playground alignment with Phase 0)
- 🏷️ Config pattern: `configs/rag.yaml` + `.env`
- 💻 Micro-Exercise: bootstrap CLI entrypoint `app/rag_answer.py`
- 📦 Deliverable: initial commit + `CONTRIBUTING.md` + runbook

## MODULE 3 — Ingestion: Clean Inputs In, Garbage Out Stopped

- 📥 Supported sources: `.pdf`, `.md`, `.txt`, `.srt` (extendable)
- 🧼 Text normalization, page headers/footers, timestamps → spans
- 🔪 Chunkers: fixed, token-aware, semantic (pros/cons)
- 💻 Micro-Exercise: run chunkers, compare chunk stats
- 📦 Deliverable: `app/ingest.py` + `data/raw/` samples + `ingest_report.md`

## MODULE 4 — Local Embeddings (No Cloud, No Leaks)

- 🔢 Picking an embedding model (speed vs. quality)
- ⚙️ Where to run embeddings: vLLM embeddings endpoint vs. lightweight runners
- 🧪 Eval: cosine distributions, nearest-neighbor sanity checks
- 💻 Micro-Exercise: embed 100 sample chunks and store vectors
- 📦 Deliverable: `app/embeddings.py` + cached vectors

## MODULE 5 — Vector Store Setup (Chroma First)

- 🧱 ChromaDB basics: collections, persist dirs, metadata filters
- 🔁 Re-ingest/update strategies; deterministic IDs & versioning
- ⚠️ Pitfalls: duplicate chunks, stale vectors, schema drift
- 💻 Micro-Exercise: write/read queries against Chroma
- 📦 Deliverable: `data/chroma/` + `app/store.py`

## MODULE 6 — Retrieval That Doesn’t Hallucinate

- 🔍 k, MMR, metadata filters, hybrid (BM25 + vectors, optional)
- 🧩 Context packaging: ordering, separators, source attribution
- 🧪 Groundedness checks & refusal policy when nothing fits
- 💻 Micro-Exercise: retrieval playground notebook
- 📦 Deliverable: `app/retrieve.py` + `phase1_notes/retrieval_playbook.md`

## MODULE 7 — Answering via Your Local vLLM (Structured Output)

- 🔗 Calling `/v1/chat/completions` locally (from Phase 0 server)
- 🧱 JSON schemas for answers, citations, and “can’t answer” states
- 🧩 Prompt templates: system + user + retrieved context
- 💻 Micro-Exercise: implement `rag_answer()` end-to-end
- 📦 Deliverable: `app/rag_answer.py` + golden-set tests

## MODULE 8 — Evaluation: Does It Actually Know “Your World”?

- 🎯 12-question QA set in `data/eval/qa_set.yaml`
- 🧪 Metrics: hit rate, citation accuracy, abstain rate, latency snapshots
- 📊 Confusion matrix to track abstain vs. answer behaviour
- 💻 Micro-Exercise: `uv run --active python -m phase1_eval.run_eval`
- 📦 Deliverable: `phase1_eval/latest_eval.json` + `phase1_eval/eval_report.md`

## MODULE 8 — Evaluation: Does It Actually Know “Your World”?

- 🎯 Build a small Q/A eval set (10–30 items) with exact answers & sources
- 🧪 Metrics: hit rate, citation accuracy, abstain rate, latency
- 💻 Micro-Exercise: run eval, generate confusion matrix & report
- 📦 Deliverable: `phase1_eval/` + `eval_report.md`

## MODULE 9 — Voice Loop (STT → LLM → TTS), Fully Local

- 🎙️ STT options (Whisper families), diarization optional
- 🗣️ TTS options (open models; voice cloning ethics/consent notes)
- 🔄 CLI loop: push-to-talk → answer → audio out
- 💻 Micro-Exercise: `voice_demo.py` using your RAG backend
- 📦 Deliverable: `app/voice_demo.py` + sample WAVs

## MODULE 10 — Guardrails & Privacy by Default

- 🔒 PII-sensitive content handling, allowlists, blocklists
- 🛡️ Refusals, uncertainty prompts, “source-only mode”
- 📜 Logging: redact, rotate, retain policy (local only)
- 💻 Micro-Exercise: add guardrails to `rag_answer()`
- 📦 Deliverable: `phase1_notes/security_policy.md`

## MODULE 11 — Packaging a Tiny Local UI (Optional Dopamine)

- 🧪 Minimal FastAPI (or simple TUI) for drag-and-drop Q/A
- 🧰 Curlable endpoints mirroring OpenAI style
- 📊 Simple latency tokens/sec readout
- 💻 Micro-Exercise: `/ask` + `/ingest` endpoints
- 📦 Deliverable: `app/server.py` (optional), `docs/api.md`

## MODULE 12 — Performance, Caching & Cost (Time) Control

- ⚙️ Retrieval caching, prompt caching, answer caching (keying rules)
- 🚀 Batch vs. single, streaming vs. non-streaming
- 📈 Record tokens/sec, latency; compare embedding sizes
- 💻 Micro-Exercise: enable cache → measure hit/miss benefits
- 📦 Deliverable: `phase1_notes/perf_notes.md`

## MODULE 13 — Operate It Like a Service (Monetizable)

- 🧾 Offer design: “Private Content Brain” package & SLA
- 🛠️ SOPs for updates, re-ingest, model swaps
- 💶 Pricing templates (setup + monthly retainer)
- 💻 Micro-Exercise: create a one-pager offer
- 📦 Deliverable: `offer_onepager_phase1.md`

## MODULE 14 — Extension Points & Roadmap (What’s Next)

- 🧭 When to introduce Docker (client installs, portability)
- 🧭 When to add LangChain/LlamaIndex (if/when complexity spikes)
- 🧠 Routing to specialized prompts/models (preview of Phase 2)
- 📦 Deliverable: `phase1_notes/roadmap.md`

---

### Phase 1 Complete — What’s in the Repo

- `app/` — `ingest.py`, `embeddings.py`, `store.py`, `retrieve.py`, `rag_answer.py`, (optional) `server.py`, `voice_demo.py`
- `configs/` — `rag.yaml`, `.env.example`
- `data/` — `raw/`, `chroma/` (git-ignored), `samples/`
- `phase1_notes/` — mental models, retrieval playbook, security, perf notes, roadmap
- `phase1_eval/` — Q/A set + `eval_report.md`
- Root docs: `README_phase1.md`, `CONTRIBUTING.md`, `offer_onepager_phase1.md`

---

**Notes on Docker & LangChain (decision preview):**

- **Default:** Skip both initially. Keep Phase 1 stack hand-rolled for control & clarity.
- **Introduce Docker** only if you need easy client installs or strict reproducibility on another machine.
- **Introduce LangChain/LlamaIndex** only if your pipeline grows (multiple retrievers, routers, tools) and handwritten code becomes brittle.
