# Preface — From Hobbyist to Operator

- Why this book exists
  - Large Language Models feel like magic until you try to make them dependable.
  - This journey turns “it works on my laptop” into a reproducible local assistant you can trust, extend, and explain.
  - You will learn the architectural instincts behind Retrieval‑Augmented Generation (RAG), not just the mechanics.

- What you will build
  - A private assistant that reasons over your files, cites sources, and refuses when it should.
  - A pipeline that’s easy to tune: chunking, embeddings, retrieval, prompting, guardrails, evaluation, UI, and performance.
  - A mental model for when to add complexity (and when not to).

- How to read this book
  - Think of it as a guided hike: every chapter points out landmarks and hazards without over‑explaining every pebble.
  - We reference code only at the function level (e.g., `retrieve`, `answer_query`)—no line‑by‑line tours.
  - Short analogies anchor complex ideas. When you catch yourself nodding, try the knobs in your own repo.

- Your progression
  - Hobbyist: get a working RAG, ask better questions, see grounded answers.
  - Practitioner: tune chunking/embeddings, craft prompts that constrain and protect, read retrieval like an engineer.
  - Operator: measure quality, set policies, ship a simple API, know when to introduce frameworks and containers.

- Guarantees we won’t break
  - Local‑first privacy. Clear, testable contracts. Conservative defaults. Safe abstentions.
  - Fewer moving parts > more glitter. Knobs over magic. Confidence over hype.

