# Module 8 – Eval Playbook (Hobbyist Edition)

Think of this as a garage logbook for testing whether the assistant truly “knows
your world.” No lab coats required.

## 1. Prep Work

- Make sure vLLM is humming in the background.
- Run the usual ingest so the latest notes are in Chroma:
  ```bash
  uv run --active python -m app.ingest --config configs/rag.yaml
  ```
- Peek at `data/eval/qa_set.yaml` — that’s the 12-question quiz you can tweak any
  time with new facts or curveballs.

## 2. What the Eval Script Does

When you run:

```bash
uv run --active python -m phase1_eval.run_eval
```

it will:

1. Ask each question in the QA set through the full rewrite → retrieve → answer loop.
2. Compare the reply against:
   - Expected phrases (term coverage)
   - Expected sources (citation check)
   - Whether it should have abstained
3. Time each call so you get a feel for latency.
4. Drop two files:
   - `phase1_eval/latest_eval.json` — raw details for data nerding
   - `phase1_eval/eval_report.md` — friendly summary with tables

## 3. Reading the Report

- **Hit rate** — of the questions that *should* get an answer, how many came back
  with the expected ideas.
- **Citation accuracy** — answers that pulled the right source ID at least once.
- **Abstain rate** — how often the assistant played it safe.
- **Confusion matrix** — four little boxes showing whether abstains happened when
  they should. Green means your guardrails worked; red means go tweak.
- Each row in the table has emojis:
  - ✅ under Hit? = vibes match the reference
  - ✖️ = missing terms or odd abstain
  - “Extra” column lists surprise citations you may want to vet

## 4. Tinkering Tips

- Add more “must_abstain: true” entries to make sure the assistant refuses
  off-topic trivia.
- Want stricter scoring? Add more expected terms or tighten the coverage threshold
  inside `phase1_eval/metrics.py`.
- Testing latency tweaks? Change `retrieval.context.max_tokens` and rerun the eval
  to see how it shifts.

## 5. Repeat Button

After any big change (new docs, new model, guardrail adjustments):

```bash
uv run --active python -m phase1_eval.run_eval --report-out phase1_eval/eval_report.md
```

Version or rename the report if you want a trail over time.

Have fun! Treat it like tuning a guitar — small turns, re-test, listen for the
sweet spot. When the hit rate climbs and abstains only trigger on out-of-scope
questions, you know the assistant is dialed in.
