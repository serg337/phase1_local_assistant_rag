## The Actor — From Concept To MVP On Top Of Your RAG Stack

### 1) Vision: What Is “The Actor”?

- Definition: An LLM instance augmented by a structured, character‑specific RAG system that gives it memory, identity, and dramatic intent.
- Not role‑play: The Actor doesn’t pretend; it becomes the character through persistent data conditioning and selective retrieval.
- Three memory strata:
  - Character Bible (identity): backstory, motivations, flaws, speech patterns, emotional triggers, personal rules.
  - Scene Context Buffer (now): current circumstances, relationships, stakes, props/wardrobe, location—updated each turn.
  - Continuity Memory (then): past scenes/beats, tone, callbacks, visual motifs; recency‑aware, session‑scoped.
- Output style: screenwriting norms—concise dialogue, optional parentheticals, and action lines; subtext over exposition.
- Guardrails: stay in voice, honor history, escalate drama slowly, reveal through behavior, never dump lore, no meta‑awareness.

### 2) Core Principles

- Grounded generation: Answer only from retrieved fragments (persona anchors, prior beats, world details).
- Contract first: Strict output schema (e.g., screenplay beats) to make style a constraint, not a wish.
- Retrieval discipline: Retrieve only what advances the next moment; over‑context leads to exposition dumps.
- Separation of concerns: Persona, scene, continuity, and world form distinct knowledge pools with explicit weighting.
- Evolvability: Everything is data‑driven (documents/metadata/configs), not code‑entangled.
- Safety defaults: Abstain on contradiction, missing citations, or meta violations.

### 3) What You Already Have (Reused As‑Is)

- Ingestion & chunking: Converts raw documents into indexable chunks with provenance metadata.
- Embeddings & vector store: Quality semantic index (BGE/GTE), persisted in Chroma.
- Hybrid retrieval: Dense + BM25 with fusion and optional reranking.
- Strict answering: JSON contracts, confidence labeling, and prompt centralization.
- Guardrails: PII/blocklist/source‑only scaffolding.
- Evaluation harness: QA datasets, confusion matrix, metrics aggregation.
- UI/API: Minimal FastAPI to ask, ingest, and inspect results.

### 4) Data Model For “The Actor” (No code—just structure)

- Collections (logical groupings; may be separate Chroma collections or a shared one with metadata):
  - Persona corpus
    - Content: `actor_bible.md`, `voice_and_style.md`, `do_dont.md`, signature phrases, flaws.
    - Metadata: `{domain: "persona", character: "<name>", priority: 3}`.
  - Scene context
    - Content: small JSON/MD snippets capturing current location, stakes, other characters, props, wardrobe, last lines.
    - Metadata: `{domain: "scene", session_id: "<id>", recency_ts: <epoch>, priority: 2}`.
  - Continuity memory
    - Content: appended beats after each turn—what happened, tone, callbacks.
    - Metadata: `{domain: "continuity", session_id: "<id>", beat_index: <n>, recency_ts: <epoch>, priority: 1}`.
  - World/lore (optional)
    - Content: setting, timeline, locations, rules of the world.
    - Metadata: `{domain: "world", series: "<name>", priority: 0.7}`.
- Document hygiene
  - Write in short, retrievable bullets with repeated anchors (names, catchphrases, traits) for consistent retrieval.
  - Avoid burying crucial identity details in long paragraphs; chunk for retrieval ease.

### 5) Retrieval As A Lightweight Mixture‑of‑Experts (MoE)

- Persona expert
  - Filter: `domain == persona` (and optional `character` match).
  - k: small (2–3). Always include to maintain voice.
- Scene expert
  - Filter: `domain == scene` AND `session_id`.
  - Ranking: recency boost by `recency_ts` with mild similarity gating.
  - k: small (2–3). Always include for grounding in the present.
- Continuity expert
  - Filter: `domain == continuity` AND `session_id`.
  - Ranking: mix of similarity and recency; include last few beats plus relevant callbacks.
  - k: moderate (4–6).
- World expert (optional)
  - Filter: `domain == world`.
  - Gate: only include when similarity > threshold to avoid lore‑dump.
  - k: small (2–4).
- Weighted fusion (concept)
  - Persona weight = 1.5
  - Scene weight = 1.3
  - Continuity weight = 1.0
  - World weight = 0.7
  - Combine expert lists via weighted reciprocal rank fusion; then apply reranker on top candidates (e.g., 12–16 → top 6–8).

### 6) Prompt & Output Contract (Screenwriting)

- System prompt guidelines (conceptual)
  - “Speak as [Character]. Use concise dialogue. Optional (parentheticals). Action lines are terse. No meta. Advance conflict subtly.”
  - “Cite only provided CONTEXT; abstain when insufficient.”
- User content packaging
  - Sections: PERSONA ANCHORS → SCENE CONTEXT → CONTINUITY BEATS → WORLD SNIPPETS.
  - Keep each section short; label clearly; order by impact (persona, scene, continuity, world).
- Output schema (example fields, no code)
  - `beats[]`: array of screenplay units.
    - `line`: dialogue string.
    - `asides`: optional internal notes/parentheticals.
    - `action`: optional action line; behavior over exposition.
  - `stage_direction`: optional compact direction for escalation or blocking.
  - `abstained`: boolean when constraints cannot be met.
  - `citations[]`: sources of retrieved anchors used for the beats.
- Constraints embedded in prompt
  - Stay in voice and history; escalate slowly; reveal through behavior; avoid lore dumps.
  - No meta references (“as an AI”, “I am just a model”).

### 7) Guardrails For The Actor

- Persona rails
  - Disallow meta phrases; block list includes “as an AI”, “out of character”.
  - Enforce style: cap action line length; penalize exposition patterns; restrict narrative POV if required.
- Continuity rails
  - Reject contradictions: wardrobe/props/location mismatches with latest continuity beats.
  - Require citations from continuity when referencing past events.
- Drama rails
  - Escalation budget per scene: restrict sudden tonal shifts; nudge toward incremental tension.
- Abstention protocols
  - If rails trigger: return empty beats, `abstained=true`, low confidence, reason for operator logs.

### 8) Scene Orchestration & Session Model

- Session lifecycle
  - `/scene/init`: capture initial conditions—who/where/stakes/relationships; create `session_id`.
  - `/scene/update`: append beats after each turn; update scene buffer + continuity memory with timestamps.
  - `/scene/reset`: clear state for the session; persona/world remain.
- Retrieval with session
  - All expert filters include `session_id` where relevant.
  - Recency boost: sort by `recency_ts` within scene/continuity; cap how much history to include each turn.
- State persistence
  - Store scene/continuity as structured docs with metadata; index upon update for instant retrievability.

### 9) Evaluation For The Actor

- Golden set design
  - Voice authenticity: does output match speech patterns, lexicon, rhythm?
  - Continuity accuracy: do callbacks and references match continuity beats?
  - Drama pacing: does tension escalate gradually rather than spiking abruptly?
  - Lore discipline: do world details appear only when relevant (no dumps)?
  - Abstain correctness: refuses when constraints unmet (e.g., conflicting scene state).
- Metrics to track
  - Persona voice score: regex/language model scoring against style anchors.
  - Continuity error rate: contradictions per 100 lines.
  - Lore‑dump rate: long monologues or action lines exceeding threshold.
  - Hit rate: term coverage for expected anchors within beats.
  - Latency/tokens/sec: ensure operator ergonomics.
- Reporting cadence
  - Per scene and per session; compare across persona/world variants.

### 10) Configuration & Knobs (Concept‑Only)

- Persona inclusion
  - `actor.persona.required`: always include top persona anchors each turn.
- Scene recency
  - `actor.scene.max_recency_ms`: bounds of scene buffer relevancy.
- Continuity depth
  - `actor.continuity.k_recent`: number of recent beats to always include.
- Fusion weights
  - `actor.fusion.weights`: persona/scene/continuity/world weighting; tune to achieve desired voice dominance.
- Style limits
  - `actor.style.max_action_words`, `actor.style.max_asides`: shape readability and behavior‑over‑exposition.
- Guardrails
  - `actor.guardrails.disallow_meta`, `actor.guardrails.block_phrases[]`, `actor.guardrails.escalation_budget`.

### 11) Minimal Viable Product (MVP)

- Data
  - Author `actor_bible.md`, `voice_and_style.md`, `do_dont.md` under `data/raw` with clear anchors.
  - Start with a single character and one world; keep documents short and dense.
- Retrieval
  - Implement expert filters conceptually by tagging metadata during ingest; ensure fusion favors persona/scene.
  - Keep rerank on; small `top_k` for crisp outputs.
- Prompt/Schema
  - Enforce screenplay schema (beats, action, abstained) via prompt contract and schema hint.
  - Use low temperature; bias toward concise dialogue.
- Guardrails
  - Turn on persona/continuity rails; log reasons on abstain.
- UI
  - Add simple session controls in UI: init/update/reset; show active session_id.
- Evaluation
  - 10–20 golden scene prompts; score voice, continuity, lore discipline; iterate weights and floors.

### 12) Operator Playbook (Day‑2 Practices)

- Before every session
  - `/scene/init` with who/where/stakes; verify persona anchors retrieve.
  - Run one dry‑run turn; confirm citations are persona + scene heavy.
- After each turn
  - `/scene/update` to append beats; inspect continuity citations.
  - If abstentions increase: relax similarity floors or increase candidate pools.
- Weekly
  - Expand golden set; compare metrics; annotate changes in a tuning log.
  - Prune world docs that cause lore‑dump temptations.

### 13) Optional Extensions

- MCP integration
  - Expose “Scene Board” (cards with who/where/props) and “Continuity Log” resources; Actor retrieves via MCP clients.
- Voice loop (Module 9)
  - Speech‑to‑text for inputs; text‑to‑speech for outputs; preserve timing cues.
- Routing / MoE beyond retrieval
  - Persona‑specialized prompt templates; world‑specific constraints; multi‑character orchestration.
- Observability
  - Add Prometheus metrics: voice score, continuity errors, abstains, latency.

### 14) Risks & Mitigations

- Over‑context → exposition
  - Mitigation: cap world k; favor persona/scene weights; limit action line length.
- Continuity drift
  - Mitigation: recency boost; require continuity citations for callbacks; abstain on contradictions.
- Meta leakage
  - Mitigation: blocklist and source‑only mode; test with adversarial cases.
- Performance cliffs
  - Mitigation: caches; small `top_k`; low `max_tokens`; measured adjustments only.

### 15) Summary

- Your Phase‑1 Assistant is the scaffold: ingestion → hybrid retrieval → strict answering → guardrails → evaluation → UI.
- “The Actor” layers a purposeful data model, expert retrieval, screenplay schema, and persona guardrails onto that scaffold.
- Build persona → add scene/continuity → fuse experts → enforce style → evaluate → iterate. No new paradigm required.
- The result: an LLM that reliably *performs* a character—grounded, consistent, and dramatically intentional.

