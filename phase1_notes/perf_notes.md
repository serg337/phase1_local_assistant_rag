# Module 12 — Performance & Caching Notes

## Quick Toggle Cheatsheet
- Settings live in `configs/rag.yaml` under `performance.cache`.
- Retrieval cache holds the context bundle so repeat questions are instant.
- Answer cache stores full responses (skips vLLM) when `debug` is false.
- Call `uv run --active python -m app.ingest ...` to flush caches (we auto-clear
  after ingest).

## Timing Nuggets
- `retrieve_ms` comes back in the retrieval payload.
- `answer_ms` and `tokens_per_sec` (when usage stats are provided by vLLM) sit
  in the answer payload.
- Use these to sanity check changes before/after swapping models or parameters.

## Friendly Bench Workflow
1. Run your question once (cold cache) and note the timings.
2. Run the same question again to see the warm-cache numbers.
3. Update chunk sizes / retriever config → re-run ingest → repeat.

Keep it simple, measure often, and annotate any interesting observations here so
future tweaks have a trail to follow.
