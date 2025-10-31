## The Actor — Technical Playbook (Merged: Concept→MVP + Method‑Actor Orchestration)

This document merges the end‑to‑end concept→MVP plan for “The Actor” with the method‑actor framing and operational knobs for multi‑character scenes. It assumes the Phase‑1 local RAG assistant is running (ingestion, hybrid retrieval, strict answering, guardrails, evaluation, API/UI).

---

### 1) Vision: What Is “The Actor”?

- An LLM instance augmented by a structured, character‑specific RAG system that gives it memory, identity, and dramatic intent.
- Not role‑play: it becomes the character inside a belief envelope created by retrieval and guardrails—no meta awareness.
- Three memory strata:
  - **Character Bible (identity):** backstory, motivations, flaws, speech patterns, emotional triggers, personal rules.
  - **Scene Context Buffer (now):** current circumstances, relationships, stakes, props/wardrobe; updated each turn.
  - **Continuity Memory (then):** past beats, tone, callbacks, visual motifs; recency‑aware, session‑scoped.
- Output style: screenwriting norms—concise dialogue, optional parentheticals, action lines; subtext over exposition.
- Guardrails: stay in voice; honor history; escalate slowly; reveal through behavior; never lore‑dump; zero meta.

---

### 2) Core Principles

- **Grounded generation:** Answer only from retrieved fragments (persona anchors, prior beats, world details).
- **Contract first:** Strict output schema (e.g., screenplay beats) makes style a constraint, not a wish.
- **Retrieval discipline:** Fetch only what advances the next moment; over‑context → exposition dumps.
- **Separation of concerns:** Persona, scene, continuity, world are distinct knowledge pools with explicit weighting.
- **Evolvability:** Data‑driven (documents/metadata/configs), not code‑entangled; change behavior via knobs.
- **Safety defaults:** Abstain on contradiction, missing citations, or meta violations.

---

### 3) What You Already Have (Reused As‑Is)

- Ingestion & chunking → indexable chunks with provenance.
- Embeddings & vector store → quality semantic index (BGE/GTE) persisted in Chroma.
- Hybrid retrieval → dense + BM25 + fusion, optional reranker.
- Answering → JSON contracts, confidence labeling, centralized prompts.
- Guardrails → PII/blocklist/source‑only scaffolding.
- Evaluation → QA datasets, confusion matrix, metrics aggregation.
- UI/API → FastAPI to ask, ingest, inspect results.

---

### 4) Data Model (No code—just structure)

- **Persona corpus**
  - Content: `actor_bible.md`, `voice_and_style.md`, `do_dont.md`.
  - Metadata: `{domain:"persona", character:"<name>", priority: 3}`.
- **Scene context**
  - Content: who/where/stakes/props/recent lines; small JSON/MD snippets.
  - Metadata: `{domain:"scene", session_id:"<id>", recency_ts:<epoch>, priority: 2}`.
- **Continuity memory**
  - Content: appended beats each turn; callbacks and motifs.
  - Metadata: `{domain:"continuity", session_id:"<id>", beat_index:<n>, recency_ts:<epoch>, priority: 1}`.
- **World/lore (optional)**
  - Content: setting, timeline, rules of the world.
  - Metadata: `{domain:"world", series:"<name>", priority: 0.7}`.
- Document hygiene: write short, retrievable bullets; repeat anchors (names, traits) to stabilize retrieval.

---

### 5) Retrieval As A Lightweight Mixture‑of‑Experts (MoE)

- **Persona expert**
  - Filter: `domain == persona` (and optional `character`).
  - k: 2–3; always included to maintain voice.
- **Scene expert**
  - Filter: `domain == scene` AND `session_id`.
  - Ranking: recency boost via `recency_ts` + mild similarity.
  - k: 2–3; always included to keep reactions “in the moment”.
- **Continuity expert**
  - Filter: `domain == continuity` AND `session_id`.
  - Ranking: blend similarity + recency; last few beats + relevant callbacks.
  - k: 4–6.
- **World expert (optional)**
  - Filter: `domain == world`.
  - Gate: include only when similarity > threshold (anti‑lore‑dump).
  - k: 2–4.
- **Weighted fusion** (concept)
  - Persona: 1.5 • Scene: 1.3 • Continuity: 1.0 • World: 0.7.
  - Fuse expert lists via weighted RRF; rerank top 12–16 → final top_k 6–8.

---

### 6) Prompt & Output Contract (Screenwriting)

- **System prompt guidelines**
  - “Speak as [Character]. Concise dialogue; optional (parentheticals); terse action lines. No meta. Advance conflict subtly.”
  - “Use only provided CONTEXT; abstain when insufficient.”
- **User content packaging**
  - Sections: **PERSONA ANCHORS → SCENE CONTEXT → CONTINUITY BEATS → WORLD SNIPPETS**.
  - Keep sections short, clearly labeled, ordered by impact (persona > scene > continuity > world).
- **Output schema (fields)**
  - `beats[]`: { `line`, `asides`?, `action`? }.
  - `stage_direction`?: compact direction for escalation/blocking.
  - `abstained`: boolean.
  - `citations[]`: sources of anchors used.
- **Constraints**
  - Stay in voice/history; escalate slowly; reveal through behavior; avoid lore dumps; no meta.

---

### 7) Guardrails For The Actor

- **Persona rails**: block meta phrases (“as an AI”, “out of character”); cap action length; penalize exposition.
- **Continuity rails**: reject contradictions (wardrobe/location/props); require continuity citations for callbacks.
- **Drama rails**: per‑scene escalation budget—discourage sharp tone spikes.
- **Abstention protocols**: on violation—return empty beats, `abstained=true`, low confidence, and a logged reason.

---

### 8) Scene Orchestration & Session Model

- **Session lifecycle**
  - `/scene/init`: who/where/stakes/relationships; create `session_id`.
  - `/scene/update`: append beats each turn; update scene buffer + continuity with timestamps.
  - `/scene/reset`: clear session state; persona/world remain.
- **Retrieval with session**: expert filters include `session_id`; recency boosts constrain “now”.
- **State persistence**: store scene/continuity as structured items with metadata for instant indexing.

---

### 9) Method‑Actor Framing (Belief, Given Circumstances, Triggers)

- **Belief envelope (no meta)**
  - Persona anchors always present; source‑only guardrail forbids unsourced claims; persona/scene weights dominate.
- **Given circumstances**
  - Scene brief: who/where/why now; stakes; relationships; constraints/taboos.
  - Persona objectives: small, sharp wants for this scene.
- **Trigger & direction**
  - Trigger = ignition (line, revelation, prop) appended to scene/continuity.
  - Direction = rails: escalate slowly, subtext first, no exposition, show don’t tell.
- **Beat budget/timeboxing**
  - Max beats per scene (e.g., 8–12) and per actor (4–6).
  - Escalation budget per actor to limit argument length and intensity.

---

### 10) Multi‑Actor Conversations (One LLM, Many Actors)

- **Shared generator**: one vLLM instance is stateless; multiple Actors change retrieval and prompts, not weights.
- **Isolation in data**: separate persona corpora, session‑scoped scene/continuity, per‑actor guardrails.
- **Turn‑taking (Director loop)**
  1) Append previous line to continuity (for all Actors in scene).
  2) Per actor: retrieve via experts (persona, scene, continuity, gated world).
  3) Prompt + guardrails → beats; append to continuity; check stop conditions.
  4) Repeat until resolution or beat budget reached.
- **Conflict engine**: per‑actor objectives; Director injects triggers and nudges toward rising action without spikes.

---

### 11) Evaluation For The Actor

- **Golden set**
  - Voice authenticity; continuity accuracy; drama pacing; lore discipline; abstain correctness.
- **Metrics**
  - Persona voice score; continuity error rate; lore‑dump rate; hit rate; latency/tokens/sec.
- **Cadence**
  - Per scene/session comparisons; annotate knob changes and deltas.

---

### 12) Configuration & Knobs (Concept‑Only)

- Persona: `actor.persona.required`, `actor.fusion.weights.persona`, `actor.guardrails.block_phrases[]`.
- Scene: `actor.scene.max_recency_ms`, `actor.scene.top_k`, `actor.scene.stakes_visible`.
- Continuity: `actor.continuity.k_recent`, `actor.continuity.callback_gate`, `actor.continuity.contradiction_action`.
- World: `actor.world.sim_threshold`, `actor.world.weight`.
- Fusion & Rerank: `actor.fusion.weights`, `actor.rerank.top_k`.
- Style/Tempo: `actor.style.max_action_words`, `actor.style.max_asides`, `beat.top_k`, `answer.max_tokens`.
- Escalation/Pacing: `escalation.budget_per_actor`, `beats.max_per_scene`, `beats.max_per_actor`.
- Safety: `guardrails.disallow_meta`, `guardrails.source_only_mode`, `guardrails.block_phrases`.

---

### 13) MVP Plan (6 Weeks)

- **Week 1 — Data modeling**
  - Author persona corpora for two characters; tag metadata (domain, character).
  - Add minimal world notes; scaffold scene_state and continuity docs.
  - Re‑ingest; confirm filters and retrieval by domain work as intended.

- **Week 2 — Retrieval routing**
  - Add expert filters conceptually (persona/scene/continuity/world) with weighted fusion and rerank.
  - Tune k and weights until retrieval previews are persona/scene heavy each turn.

- **Week 3 — Prompt & schema**
  - Enforce screenplay schema (beats, action, abstained) in output contract.
  - Keep temperature low; favor concise dialogue.

- **Week 4 — Guardrails & loop**
  - Extend guardrails with persona/continuity/lore rules; block meta.
  - Implement Director turn‑taking and beat budgets conceptually; define stop rules.

- **Week 5 — Evaluation**
  - Build an Actor eval set: 10–20 prompts rating voice, continuity, pacing, abstentions.
  - Track voice score, continuity errors, lore‑dump rate, latency; iterate knobs.

- **Week 6 — Demo polish**
  - UI: add session init/update/reset; show active speaker and recent beats with citations.
  - Run scripted scenes; collect feedback; finalize weights/floors and rails.

---

### 14) Risks & Mitigations

- Over‑context → exposition: cap world k; boost persona/scene weights; limit action length.
- Continuity drift: recency boost; require continuity citations; abstain or correct on contradiction.
- Meta leakage: blocklist and source‑only mode; adversarial tests.
- Performance cliffs: caches; small `top_k`; low `max_tokens`; measured adjustments only.

---

### 15) Summary

- Your Phase‑1 Assistant is the scaffold: ingestion → hybrid retrieval → strict answering → guardrails → evaluation → UI.
- The Actor layers a purposeful data model, expert retrieval, screenplay schema, and persona guardrails onto that scaffold.
- Build persona → add scene/continuity → fuse experts → enforce style → evaluate → iterate.
- One good generator (vLLM) + two grounded RAG “brains” yields believable, divergent voices in natural conversation.

