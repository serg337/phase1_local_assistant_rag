## Control Manual — Phase 1 Local RAG Assistant

### What It Does

- Local, private RAG assistant: indexes your docs, retrieves the most relevant chunks, and answers with citations.
- Stack: Python orchestration, SentenceTransformers embeddings, ChromaDB vector store, BM25 lexical search, optional reranker, vLLM for generation, FastAPI UI/API.
- Principles: local-first (no cloud), explainable (citations), safe (guardrails/abstentions), tunable (all knobs in config/env), measurable (eval metrics).

### How You Run It

- Pre-run: start vLLM on 8001 and set `VLLM_BASE_URL` to `http://127.0.0.1:8001`.
- Index: `make ingest` (reads `configs/rag.yaml`, builds Chroma + BM25 cache).
- UI: `make serve` and visit `http://127.0.0.1:8000`.
- CLI: `make answer` sample; `make retrieve` preview retrieval; `make eval` score quality.
- Tests: `make test` (all critical paths).
- Ports: FastAPI on 8000; vLLM on 8001; don’t collide them.

### Top-Level Knobs (Environment)

- `VLLM_BASE_URL` (string): URL to your vLLM server. Use `http://127.0.0.1:8001`. Wrong port yields JSON parse errors/404s.
- `RAG_CHAT_MODEL` (string): model name for chat completions. E.g., `mistralai/Mistral-7B-Instruct-v0.2`.
- `EMBED_MODEL_ID` (string): embeddings model for retrieval. Default recommended `BAAI/bge-base-en-v1.5`.
- `PROJECT_ROOT` (path): absolute project root used by config interpolation.
- `DATA_RAW`, `CHROMA_DIR` (paths): raw docs folder, Chroma persist folder.
- `CHUNK_SIZE`, `CHUNK_OVERLAP` (ints): override ingestion chunk sizing; larger size = more context, fewer chunks.
- `TOP_K` (int): default number of selected chunks; higher increases recall/latency.
- `METRIC` (string): vector store metric; typically `cosine`.
- `LOG_LEVEL` (string): logging verbosity.
- `TIMEZONE` (string): used if you add time-based features later.
- `API_HOST`, `API_PORT` (strings): reserved; FastAPI currently binds via Makefile command.

What to expect:
- Changing env overrides YAML where `${VAR}` appears.
- Wrong `VLLM_BASE_URL` causes 404 and abstentions (guarded). Fix by pointing to the actual vLLM port.

### Config Knobs (configs/rag.yaml)

- `project_root` (string): expanded from `.env`; used for relative paths.

- `ingestion`:
  - `data_raw_dir` (path): location of raw inputs.
  - `allowed_ext` (list): `[".md",".txt",".pdf"]`; add `.srt` as needed.
  - `chunk_size` (int): default 800; increase for longer sections, decrease for lists.
  - `chunk_overlap` (int): default 120; small overlap preserves continuity.
  Expected: Larger chunks improve coherence but risk truncation in context packing.

- `embeddings`:
  - `runner` (string): `"local"` or future `"vllm-embeddings"`.
  - `model` (string): embeddings HF model (default BGE base).
  - `batch_size` (int): for `SentenceTransformer.encode`; increase for faster ingest on GPU.
  - `normalize` (bool): l2-normalize vectors; keep true for cosine.
  - `device` (string): `"cpu"` or `"cuda"`; GPU speeds up embeddings.
  Expected: Switching model dimension requires wiping `data/chroma/` and re-ingesting.

- `store`:
  - `collection_name` (string): Chroma collection id.
  - `persist_directory` (path): where vectors live.
  - `distance` (string): `"cosine"` is standard for BGE.
  - `chunk_cache` (path): JSONL for BM25.
  Expected: Delete `persist_directory` when embedding model changes to avoid dimension errors.

- `retrieval`:
  - `top_k` (int): final selected chunks; 5–8 is a sweet spot.
  - `strategy` (string): `"mmr"` or `"topk"` (MMR diversifies).
  - `mmr_lambda` (float): 0 relevance-only, 1 diversity-heavy; default 0.5.
  - `pool_multiplier` (int): candidate expansion for MMR; 4 = k*4 candidates.
  - `where` (object): metadata filters; e.g., `{ "doc_id": "accountability_leadership" }`.
  - `context`:
    - `ordering` (string): `"score_desc"`, `"doc_id"`, or `"chunk_id"`; affects narrative flow.
    - `separator` (string): delimiter between chunks.
    - `header_template` (string): provenance header format.
    - `max_tokens` (int): context budget proxy; higher risks hitting LLM context limits.
  - `min_similarity` (float): per-chunk similarity floor; lower = more talkative, higher = more abstentions.
  - `min_avg_topk_similarity` (float): average floor; similar tuning effect.
  - `hybrid`:
    - `enabled` (bool): use BM25+dense; true recommended.
    - `dense_k`, `bm25_k` (ints): candidate pool sizes; raise to increase recall.
    - `fuse` (string): `"reciprocal_rank_fusion"` is robust default.
  - `rerank`:
    - `enabled` (bool): enable BGE cross-encoder rerank; improves precision at small latency cost.
    - `model` (string): e.g., `BAAI/bge-reranker-base`.
    - `top_k` (int): rerank only top-K; small value saves time.
  Expected: Raise `dense_k`/`bm25_k` for recall; use rerank for sharper top; adjust floors to tune abstain/answer balance.

- `answer`:
  - `model` (string): vLLM chat model name (must match vLLM serve).
  - `max_tokens` (int): answer token budget; higher = longer outputs, more latency.
  - `temperature` (float): 0–1; lower = deterministic, higher = creative (not recommended for RAG).
  - `top_p` (float): nucleus sampling; keep 1.0 for deterministic-ish behavior.
  - `schema` (string): `"answer_v1"`; do not change unless extending the contract.
  - `citations` (bool): keep true; disables only if testing.
  - `format` (string): `"json"`; contract enforcer.
  - `confidence.thresholds` (floats): `high`, `medium` similarity thresholds; adjust to match retrieval distributions.
  Expected: Lowering `temperature` reduces drift; the schema ensures guardrail-friendly outputs.

- `query_rewrite`:
  - `enabled` (bool): false to bypass LLM rewrite; helpful if vLLM is offline.
  - `model` (string): defaults to `answer.model` or `RAG_CHAT_MODEL`.
  - `max_tokens` / `temperature` (numbers): tighter = more literal rewrites.
  Expected: Rewrite improves retrieval phrasing; turn off to isolate retrieval behavior.

- `vllm`:
  - `base_url` (string): default `${VLLM_BASE_URL:-http://127.0.0.1:8001}`.
  - `endpoints` (paths): override if vLLM exposes different routes; defaults `/v1/chat/completions`, `/v1/embeddings`.
  Expected: Wrong base URL or port returns 404; pipeline abstains safely (now returns error in payload when debug enabled).

- `guards`:
  - `pii_scanning.enabled` (bool): emails/phones regex; turn on for safer defaults.
  - `block_emails`, `block_phone_numbers` (bools): enable specific checks.
  - `blocklist_patterns` (list): regex strings for organization-sensitive terms.
  - `source_only_mode` (bool): require citations; forces abstain without sources.
  Expected: More guardrails increase abstentions; balanced with thresholds & retrieval quality.

- `logging`:
  - `level` (string): `"INFO"` is fine; `"DEBUG"` for deep dives.
  - `file` (path): where logs write; ensure disk space.
  - `events` (keys): booleans for detailed event logging (if you wire them in).

- `outputs`:
  - `dir`, `filename_pattern` (strings): where to persist outputs if you add saving.

- `performance`:
  - `cache.retrieval.enabled`, `max_size` (bool/int): cache retrieval payloads; larger saves vector queries.
  - `cache.answer.enabled`, `max_size` (bool/int): cache final answers; saves LLM calls.
  - `telemetry.tokens_per_sec` (bool): expose tokens/sec when vLLM returns usage.
  Expected: Caches speed repeats; `ingest` invalidates automatically.

### CLI Flags (Module Entrypoints)

- `python -m app.ingest --config configs/rag.yaml`
  - Ingests files, builds vectors, writes BM25 cache; invalidates in-memory caches.

- `python -m app.retrieve --config configs/rag.yaml --query "..." --top-k 5 --dense-only --metadata FIELD=VALUE --ordering score_desc --debug`
  - `--top-k`: override final selection size for this run only.
  - `--dense-only`: disable BM25+fusion; sanity-check vector search.
  - `--metadata`: add equality filters per key.
  - `--ordering`: pick context order.
  - `--debug`: print full JSON payload.

- `python -m app.rag_answer "question" --config configs/rag.yaml --no-rewrite --debug`
  - `--no-rewrite`: bypass query rewriting.
  - `--debug`: include prompt + raw LLM response in payload.

- `python -m phase1_eval.run_eval --config configs/rag.yaml --qa-set data/eval/qa_set.yaml --json-out phase1_eval/latest_eval.json --report-out phase1_eval/eval_report.md`
  - Override paths as needed for evaluation sets and outputs.

### HTTP Interface (FastAPI)

- `GET /`: HTML playground UI with rewrite and debug toggles.
- `GET /health`: returns `{"status":"ok"}` when server is ready.
- `POST /ingest`: re-ingests (files, chunks), clears caches; returns `{files, chunks}`.
- `POST /ask`:
  - JSON: `{ "question": "...", "rewrite": true|false, "debug": true|false }`
  - Returns: `{answer, retrieval, guardrails, timings}`; with `debug: true` includes prompt and raw LLM data.

Expectations:
- If vLLM is unreachable: returns abstention + `error.llm_unreachable` and timings.

### What Each Knob Does (Quick Effects)

- Chunk size ↑: fewer, richer chunks; risk of exceeding context; may boost coherence.
- Overlap ↑: better continuity; slight duplication; minor recall gains.
- top_k ↑: higher recall; larger context; increased latency.
- dense_k/bm25_k ↑: more candidates; improved recall; higher compute.
- min_similarity/min_avg_topk_similarity ↑: more abstentions; stricter answers; fewer low-confidence replies.
- rerank.enabled true: better precision in top results; adds latency (small if top_k small).
- answer.temperature ↓: more grounded answers; less creativity; better consistency.
- answer.max_tokens ↑: lengthier outputs; more latency; watch quota/perf.
- query_rewrite.enabled false: isolates retriever; helpful for debugging or when LLM down.
- performance.cache sizes ↑: faster warm repeats; memory use up; clear on ingest to avoid staleness.
- source_only_mode true: hardens against hallucination; abstain when no citations present.

### Operational Recipes

- Switch embedding models: set `EMBED_MODEL_ID`, `rm -rf data/chroma`, `make ingest` (fixes dimension mismatch).
- vLLM crash on memory: lower `--gpu-memory-utilization` and `--max-model-len`; free GPU with `nvidia-smi`.
- Port collisions (404 on `/v1/chat/completions`): ensure FastAPI stays on 8000 and vLLM on 8001; set `VLLM_BASE_URL`.
- Many abstentions but relevant context preview: lower similarity floors or increase candidate pools; enable rerank.
- Off-topic answers: raise floors, enable source-only mode, double-check prompt schema and instructions.

### Troubleshooting Signals

- “InvalidArgumentError: dimension mismatch”: re-ingest with cleared `data/chroma/`.
- “404 /v1/chat/completions”: wrong `VLLM_BASE_URL` or vLLM not running; UI still answers with abstention if guarded.
- `weak=true` often: boost candidate pools, reconsider chunking strategy, verify embeddings model quality.
- Slow answers: shrink `retrieval.context.max_tokens`, enable caches, lower `answer.max_tokens`.

### What You Should Expect

- With sensible defaults (BGE base, k=5–8, hybrid+rerank), answers cite your docs, refuse when off-topic.
- Minimal changes—via env and YAML—control the system; you rarely need to edit code to tune behavior.
- Evaluation report (`phase1_eval/eval_report.md`) lets you quantify gains/losses as you adjust knobs.
- The UI on 8000 is a thin, dependable playground; vLLM on 8001 is the compute engine; keep them separate.

