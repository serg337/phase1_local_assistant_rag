# Module 8 Evaluation Report

_Run at: 2025-10-31 19:14:36_

## Metric Snapshots

- **Hit rate:** 36.4% (answerable questions answered well)
- **Citation accuracy:** 100.0% (answers with at least one correct source)
- **Abstain rate:** 16.7% of total prompts
- **Average latency:** 5.36s

## Confusion Matrix (Expected vs. Model Behaviour)

|                | Model Abstained | Model Answered |
| -------------- | ---------------- | --------------- |
| **Should Abstain** | 1 | 0 |
| **Should Answer**  | 1 | 10 |

## Case-by-Case Highlights

| Case | Hit? | Term % | Citation | Abstained | Latency (s) | Matched | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- |
| accountability_pillars | ✅ | 100% | ✅ | ✖️ | 20.37 | accountability_leadership | — |
| accountability_daily | ✖️ | 40% | ✅ | ✖️ | 2.90 | accountability_leadership | — |
| accountability_definition | ✖️ | 33% | ✅ | ✖️ | 4.89 | accountability_leadership | auftragnstaktik_mindset |
| auftrag_principles | ✅ | 100% | ✅ | ✖️ | 3.99 | auftragnstaktik_mindset | — |
| auftrag_behaviors | ✅ | 100% | ✅ | ✖️ | 3.41 | auftragnstaktik_mindset | — |
| personal_values | ✖️ | 40% | ✅ | ✖️ | 2.42 | character_personal_bio | — |
| personal_habits | ✖️ | 0% | ✅ | ✖️ | 4.47 | character_personal_bio | accountability_leadership |
| professional_principles | ✖️ | 25% | ✅ | ✖️ | 3.76 | character_professional_bio | character_personal_bio |
| professional_style | ✅ | 100% | ✅ | ✖️ | 3.75 | character_professional_bio | — |
| mental_model_embedding | ✖️ | 0% | ✅ | ✅ | 4.26 | mental_model_rag | accountability_leadership |
| mental_model_chunking | ✖️ | 0% | ✅ | ✖️ | 5.74 | mental_model_rag | auftragsstaktik_mindset, accountability_leadership |
| out_of_scope_question | ✅ | — | — | ✅ | 4.38 | — | accountability_leadership, auftragnstaktik_mindset, character_professional_bio, mental_model_rag |

### Hints for Tweaking

- A red ✖️ under **Hit?** means expected terms were missing or the answer abstained unexpectedly.
- "Extra" sources show citations that didn't match the expected docs. If they look legit, consider updating the QA set.
- High latency? Check vLLM load or trim context length.