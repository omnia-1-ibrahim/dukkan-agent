# Lab 2d — RAG evaluation

Team: ____  ·  Question set: `eval/rag_questions.jsonl` / **`eval/reference_questions.jsonl`** (circle one)
Model (`DUKKAN_MODEL`): gemini-3.5-flash-lite  ·  Judge (`JUDGE_MODEL`): gemini-3.5-flash-lite  ·  Embedding model: intfloat/multilingual-e5-small

## Scores

Paste the row that `python eval/evaluate_rag.py --label <name>` prints. Record every run, even when a score gets worse.

| Run | Questions | Hit rate @5 | MRR | Correctness | Faithfulness | Citation accuracy | What changed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| baseline | 10 | 89% | 1.00 | 100% | 100% | 100% | nothing (Lab 2a solution) |
| franco-to-en | 10 | 89% | 0.94 | 100% | 100% | 100% | Franco questions now search only the English policy files |

## The three worst cases (step 3)

| Question ID | Failed at (retrieval / answer) | Why, in one line | Fix to try (slide 28) |
| --- | --- | --- | --- |
| R05 | retrieval | Franco question: the expected sections (returns.en.md §2.3 and §3) were not both in the top 5; the baseline top 5 was mostly Arabic files with similarity scores all around 0.80 to 0.82, and returns.en.md §3 only appeared at rank 8 | restrict Franco to the English files (tried), or rerank / keyword match on "sale" |
| R07 | none (weakest scores) | hit at rank 1 but only 0.81 similarity, and the rest of its top 5 is unrelated shipping and warranty chunks | none needed |
| R10 | none (correctly refused) | not in the policies; its top 5 are unrelated chunks at similar scores, so nothing in the scores signals "no answer" | none needed |

## The one change we made (step 4)

- Change: in `LANGUAGE_TO_DOC` in `dukkan/rag/search.py`, `"franco"` went from `None` (search both languages) to `"en"`. No re-ingest was needed because the language filter is applied at search time.
- Why we expected it to help: the expected sections for the Franco question are in the English files, but the Arabic chunks were crowding the top 5.
- Why the scores moved (one sentence, even if they got worse): Hit rate stayed at 88.9% because R05 still misses at least one expected section in the top 5, and MRR dropped from 1.00 to 0.94 because the first expected chunk for R05 moved from rank 1 to rank 2.

## Spot check (judge vs us)

Read two answers yourself. Did you agree with the judge's verdict? If not, which one and why:

- R05: the expected answer says a damaged sale item can be returned within 30 days of delivery, with the damage reported within 48 hours with a photo. The agent's answer mentioned the 48 hours and the photo but not the 30-day window, and the judge still marked it correct. We would call it mostly correct but incomplete, so we only partly agree with the judge.
- R09: ____ (read this answer yourself: the expected answer says the motor is covered if it is a manufacturing defect; does the agent's answer mention that condition?)

## Through the coordinator (step 6)

Lab 2a question 1 ("Can I return shoes I wore once?") through `dukkan_coordinator`: routed to returns_agent , cited returns.en.md §2.2 .

The agent answered: "No, clothing and shoes that have been worn, even once, cannot be returned unless they are defective [returns.en.md §2.2]."