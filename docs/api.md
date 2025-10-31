# Mini Local API (Module 11)

Bring up the server:

```bash
uv run --active uvicorn app.server:app --reload
```

## UI

- `GET /` — lightweight HTML playground for quick Q/A tests (uses fetch under the hood).
- `GET /favicon.ico` — empty response to keep browsers happy.

## API Endpoints

### `GET /health`
Quick sanity check.

### `POST /ingest`
Re-runs the ingestion pipeline.

- Response: `{ "files": <int>, "chunks": <int> }`

### `POST /ask`
Ask a question against the local RAG brain.

```json
{
  "question": "What are the pillars of accountability leadership?",
  "rewrite": true,
  "debug": false
}
```

- `rewrite` (default `true`) toggles the query rewrite helper.
- `debug` (default `false`) forwards the extra debugging info from the CLI.

Response mirrors the CLI payload:

```json
{
  "answer": { "answer": "...", "citations": [...], "confidence": "medium", "abstained": false },
  "retrieval": { "selected": 5, "avg_sim": 0.61, ... },
  "guardrails": { "triggered": false }
}
```

## Hobbyist Tips
- Use `curl` or a tiny frontend to hit `/ask`.
- Keep the server local; there’s no auth hardening yet.
- Re-run `/ingest` after adding files under `data/raw/`.
