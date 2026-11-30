# FYP I evaluation evidence

The 30 November 2026 Kaggle pilot compared two ways of giving Qwen2.5-7B access to the same synthetic cases. The retrieval condition selected lexical matches from source chunks. The full-text condition received the complete record as one passage. Both used Qwen2.5-7B Instruct Q4_K_M in Ollama 0.40.19 on Tesla T4 hardware, temperature 0, an 8,192-token context and a 1,200-token output limit.

| Held-out measure | Retrieval | Full record text |
| --- | ---: | ---: |
| Valid structured outputs | 5 of 6 | 5 of 6 |
| ROUGE-1 F1, case mean | 0.407 | 0.437 |
| ROUGE-2 F1, case mean | 0.274 | 0.258 |
| ROUGE-L F1, case mean | 0.389 | 0.387 |
| Reference-fact coverage, case mean | 73.3% | 80.0% |
| Claims with a valid source ID | 11 of 11 | 2 of 14 |
| Median generation time, all six cases | 7.93 s | 7.26 s |

The scores use the same five valid case pairs (B, C, D, G1 and G2). Both case F outputs placed plain strings where the schema required claim objects. The image cases used companion text. The three development cases are included in the raw evidence.

- In case C, both outputs acknowledged that allergy and medication information was missing. The lexical reference-fact check gave both zero because the wording differed from the expected phrases.
- In case D, the full-text response recorded that the earlier medicine had been stopped. The retrieval response listed the earlier and later medicines and flagged a conflict, but omitted the stop. The full-text response also described a blood-pressure conflict that the source notes do not document.
- The full-text outputs often copied an entire source header into the ID field or shortened the ID. This reduced the citation-validity score even where the claim text was supported. The score measures ID validity under the two prompt formats.
- The short cases often supplied essentially the same source text in both conditions. The mixed scores support further evaluation with larger cases and comparable citation formatting.

`RAG_Kaggle_latest.json` contains the raw prompts, outputs and recomputed metrics. The CSV records the eligibility of each row. `RAG_Kaggle_run-metadata.json` records the model digest and software configuration, and the manifest records the fixed case split. The [Kaggle notebook](../../../experiments/summarization/MediSummarize_Summarization_Kaggle.ipynb) contains the evaluator and case files.

## Follow-up on the original cases

The follow-up used the same model digest, six test cases, three development cases and decoding settings. Both revised runs required the summary schema and used matching short source IDs. The second run also instructed the model to preserve dated changes. All 36 outputs passed schema validation, including both versions of both responses to the noisy transcription in case F.

| Test measure | Format and IDs, RAG / full text | Timeline added, RAG / full text |
| --- | ---: | ---: |
| Valid structured outputs | 6/6 · 6/6 | 6/6 · 6/6 |
| Reference-fact coverage, case mean | 83.3% · 83.3% | 77.8% · 77.8% |
| Claims with a valid source ID | 15/15 · 15/15 | 10/10 · 10/10 |
| ROUGE-L F1, case mean | 0.360 · 0.365 | 0.452 · 0.361 |

On the five cases both original methods could score, the format-and-ID revision covered 80.0% of expected facts in both conditions. The original scores on those cases were 73.3% for retrieval and 80.0% for full text. The six-case means above include the newly valid responses for case F.

- **Case D, dated medication changes.** Both format-and-ID responses recorded the stop and cited the later note. With the timeline instruction, the full-text response included the exact stop date and the retrieval response omitted the stop. The automatic metric also missed the full-text response's dated paraphrase.
- **Case F, uncertain transcription.** The format-and-ID responses preserved the noisy source reading and marked it uncertain. The timeline responses placed the intended value in the findings alongside an uncertainty warning. The fixture includes both the noisy and intended values, so this check measures how the system communicates uncertainty.
- **Case B, citation coverage.** The timeline responses moved both documented vital signs into the unresolved field. These statements lacked structured citations and were outside the automatic claim count. Valid source IDs measure references on structured claims and do not measure whether all findings have citations.

The format-and-ID revision had higher reference-fact coverage and more structured claims with valid IDs than the timeline variant. All nine revised case pairs had identical input prompts because retrieval selected every available passage. This follow-up verifies the format and ID fixes on known cases. A fresh test set with longer records is needed to measure retrieval benefit.

The [follow-up notebook](../../../experiments/summarization/MediSummarize_Summarization_Followup_Kaggle.ipynb) reproduces the runs. The [format-and-ID outputs](follow-up/structured/latest.json), [timeline outputs](follow-up/timeline/latest.json) and [run metadata](follow-up/run-metadata.json) preserve the full evidence.

## Handwriting and mock evidence

The [handwriting experiment](../../../experiments/handwriting/results-2026-11-14.md) measured all three OCR systems on 1,115 official word crops. Import `OCR_Kaggle_verified-results.json` under **System → Evaluation results** to view the three runs in the app.

The separately labeled `MOCK_ONLY` records retain the 9 November harness dry run. All 18 rows are marked non-reportable.
