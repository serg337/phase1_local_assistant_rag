# Chapter 7 — The Writer’s Discipline: Prompts, Contracts, and JSON

- The contract mindset
  - LLMs generate anything; operators want specific things. We bind the model to a schema and rules.
  - Our schema: `{answer, citations[], confidence, abstained}`. Anything else is noise.

- Prompt as process
  - `PromptConfig`: system tone, schema hint, abstain clause, formatting. (Centralize wording; tweak without code changes.)
  - `build_user_prompt`: question → instructions → context → citations index. (Teach the model to echo provenance.)

- Asking the model
  - `_ask_model`: OpenAI‑compatible POST; `response_format=json_object` nudges structured output.
  - `_parse_answer_json`: resilient parsing with a safe fallback abstention.

- Truth over swagger
  - `AnswerSchema`: validates output, normalizes fields.
  - `_confidence_from_stats`: derive confidence from retrieval strength, not model self‑esteem.
  - `enforce_guardrails`: final policy check—PII, blocklist, source‑only—then deliver.

- Latency sanity
  - Cache repeated answers under the same rewrite setting.
  - Track `answer_ms`, `tokens_per_sec` for realistic expectations and capacity planning.

- A note on tone
  - Good prompts reduce hallucinations; great retrieval kills them.
  - If you feel tempted to “just prompt harder,” look at your chunks first.
