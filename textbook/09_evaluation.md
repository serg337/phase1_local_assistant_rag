# Chapter 9 — Measuring What Matters: Evaluation & Metrics

- Good tests feel like conversations
  - A test set should pose questions your users will actually ask.
  - Include “must abstain” trick questions; refusal correctness matters as much as eloquence.

- The harness
  - `load_cases`: parse YAML → `EvalCase` with expected terms/sources. (Normalize cases for repeatability.)
  - `evaluate_case`: run pipeline; compute term coverage, citation matches, abstention, latency. (Score results.)
  - `aggregate_metrics`: hit rate, citation accuracy, abstain rate, avg latency. (Summarize performance.)

- Reading the matrix
  - TP (should abstain + did) = safety working.
  - FP (should answer + abstained) = retrieval too strict or LLM unreachable.
  - TN (should answer + answered) = happy path.
  - FN (should abstain + answered) = dangerous; fix immediately.

- How to tune with metrics
  - If hit rate low but citations ok → chunk size/overlap.
  - If citations off → retrieval thresholds or reranking.
  - If abstain rate high → relax floors or improve rewrite.

- Culture of evidence
  - Keep a short changelog of knobs modified and metric deltas.
  - Demote “feels better” changes unless they also move the numbers.
