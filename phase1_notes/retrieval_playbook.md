# Retrieval Playbook (Module 6)

Think of this as a tuning cheat-sheet for the local assistant. It explains
which knobs we have, what they do, and how to experiment without accidentally
hallucinating.

## 1. First Run Checklist

- **Ingest**: `uv run --active python -m app.ingest --config configs/rag.yaml`
- **Retrieve**: `uv run --active python -m app.retrieve --query "what is accountability leadership?"`
- If the preview prints `weak=True`, treat that as a hint to tweak chunk sizes,
  similarity floors, or metadata filters before letting the model answer.

## 2. Retrieval Layers at a Glance

1. **Dense search** (Chroma + BGE/MiniLM embeddings)
   - Controlled by `retrieval.top_k` and `retrieval.min_similarity`
2. **BM25 overlay**
   - Cached via `data/chunk_cache.jsonl`
   - Config: `retrieval.hybrid.*`
3. **Fusion / Rerank**
   - Fusion: `retrieval.hybrid.fuse`
   - Optional rerank: `retrieval.rerank.*`

Only chunks that make it through those stages become context. If *all* kept
scores fall below the configured floors, we surface `weak=True` so the answerer
can abstain.

## 3. Context Packaging

- Ordering defaults to `score_desc`, but you can try `doc_id` or `chunk_id`
  for more narrative continuity (`retrieval.context.ordering`).
- Separator + header formatting live in `retrieval.context.*`. Edit those if the
  model responds better to different signage.
- `max_tokens` is a soft cap. We translate it into ~4 chars per token and trim
  aggressively so the model prompt stays within budget.

## 4. Metadata Filters (Quick Examples)

Add a filter in one of two ways:

```sh
uv run python -m app.retrieve --query "" --metadata doc_id=character_personal_bio
```

or set it permanently in `configs/rag.yaml`:

```yaml
retrieval:
  where:
    doc_id: character_personal_bio
```

Multiple filters stack, and the CLI accepts repeated `--metadata key=value`
flags.

## 5. Hybrid & Similarity Heuristics

- **Dense/BM25 mix**: disable quickly with `--dense-only` if you want to sanity
  check vector search by itself.
- **Similarity floors**: we bumped `min_similarity` to `0.40` and
  `min_avg_topk_similarity` to `0.45`. Anything weaker kicks off the refusal
  path so the answering model doesn’t invent filler.

## 6. Weak Retrieval vs. Refusal

- `weak=True` is emitted when every surviving chunk is below the per-chunk
  floor *or* the mean drops below the `min_avg_topk_similarity` threshold.
- The answering pipeline treats that as a “you should abstain” hint, unless the
  model somehow returns a confident, grounded answer anyway.

## 7. Playground Notebook

Open `notebooks/retrieval_sandbox.ipynb` for an interactive flow. Each cell is
annotated in hobbyist language—no jargon walls—so you can tweak knobs and see
what changes without reading the whole codebase.

## 8. Troubleshooting Cheats

| Symptom | Likely Cause | Fix |
| --- | --- | --- |
| `weak=True` constantly | similarity floors too strict, or corpus too tiny | drop `min_similarity` a bit or chunk larger |
| Chroma dimension mismatch | switched embedding models | delete `data/chroma/` and re-ingest |
| Notebook can’t import modules | forgot to activate `.venv-production` or set `PYTHONPATH` | `source .venv-production/bin/activate` + restart kernel |

## 9. Next Experiments

- Try bumping `retrieval.hybrid.dense_k` to 16 and see if the fusion mix changes.
- Toggle reranking on with `retrieval.rerank.enabled: true` once the
  FlagEmbedding models are installed.
- Capture hard questions + outcomes to grow a proper evaluation set for Module 8.

Happy tinkering! Let the logs guide you and keep those refusal thresholds high
when the context feels shaky.
