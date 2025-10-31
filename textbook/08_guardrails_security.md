# Chapter 8 — Guardrails: The Safety Net You Actually Use

- Safety isn’t afterthought; it’s API design
  - Decide what “no” looks like before shipping “yes”.
  - Our “no”: empty answer, `abstained=true`, low confidence, reason logged.

- Three simple rails
  - PII scanning (emails, phones): stop accidental leakage; easy to extend for IDs, keys.
  - Blocklists: catch your org’s red‑flag terms (e.g., “master password”).
  - Source‑only mode: if no citations, no answer—prevents confident fiction.

- `enforce_guardrails(answer, stats, cfg)` in practice
  - Input: validated `AnswerSchema`, retrieval stats, policy config.
  - Output: possibly modified answer (abstained) and a reason string.

- Operational posture
  - Log refusals with minimal context; don’t log raw user text if sensitive.
  - Treat guardrail triggers as events to review, not just counters.

- Ethics in local assistants
  - Private ≠ harmless. Design for consent, intent, and least surprise.
  - Refuse outside‑scope questions early; teach users the boundaries.
