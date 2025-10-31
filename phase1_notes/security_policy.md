# Phase 1 Security & Guardrail Notes

A lightweight checklist for keeping the assistant private and respectful.

## Data Handling
- Stay local: embeddings, Chroma, and vLLM never leave the machine.
- `.env` holds sensitive paths — keep it out of version control.
- When sharing eval outputs, scrub `phase1_eval/latest_eval.json` if it contains
  anything personal.

## Guardrails (Module 10)
- PII scanner blocks obvious emails and phone numbers before answers leave the
  pipeline.
- Blocklist patterns live in `configs/rag.yaml` under `guards.blocklist_patterns`.
  Tweak these to catch internal project names, credentials, etc.
- Set `source_only_mode: true` if you want the assistant to stay silent unless a
  citation is attached.

## Logging
- Application logs (`logs/rag.log`) should never store raw queries when dealing
  with sensitive content. Add redaction or keep logs disabled in production.
- Rotate or delete `logs/` routinely if you do enable them.

## Operational Habits
- Regenerate the QA eval set when new knowledge is added — it doubles as a smoke
  test for policy regressions.
- Run `uv run --active python -m phase1_eval.run_eval` after changing guardrails
  to see how abstain behaviour shifts.
- Document any custom blocklist/allowlist decisions here for teammates.

Keep it simple, keep it local, and always err on the side of caution when in
source-only mode.
