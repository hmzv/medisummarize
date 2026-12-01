# MediSummarize paired evaluation with 30 patient records

This is a new synthetic evaluation set. It contains **30 distinct patient charts**, each with **24 dated notes from January through November 2026**. The charts use a consistent encounter template and cover different conditions, treatments, timelines, and outstanding questions. The original six-case pilot and the five-patient demonstration bundle are separate.

The completed Kaggle export is `MediSummarize_30_Case_Evaluation_Results.zip`. The [second comparison](../synthea-evaluation-30/START_HERE.md) uses 30 additional Synthea charts and the same model and evaluator.

| File | Use |
| --- | --- |
| MediSummarize_30_Heldout_Charts.zip | Browse the 720 source notes, case index, and reference answers offline. |
| MediSummarize_30_Case_Evaluation_Kaggle.ipynb | Run the comparison. This notebook includes all 30 charts and the evaluator. |

## Run in Kaggle

1. Import the notebook into Kaggle.
2. Under **Session options**, select **GPU T4 x2** and turn **Internet** on.
3. Choose **Run All**. The initial setup downloads Ollama and Qwen2.5-7B.
4. Download **MediSummarize_30_Case_Evaluation_Results.zip** from the final cell or the outputs under /kaggle/working.
5. Review the results before adding numbers to the report. The ZIP contains all responses, paired statistics, dated reference facts, and run settings.

The notebook runs the **same model and output schema** with either retrieved passages or all source passages. Each patient contributes one pair, for **60 attempted summaries**. The same short citation IDs identify the same source passages in both conditions. The notebook records original responses, including invalid JSON. Rerunning the final cell in the same session reuses completed responses for the same input and model settings.

The results ZIP is for evaluation and review. **Records → Import demo ZIP** is for the separate saved-demo format.

## Review the results

- **paired-summary.json** counts completed and valid outputs in each condition. It computes means on the cases where **both** methods produced reportable outputs. Check the number of valid pairs before citing an average.
- **outputs.csv** shows each case and condition, including source counts, validity, and automatic scores. **outputs.json** includes raw responses and prompts for inspection.
- **reference-facts.csv** lists eight source-backed facts per patient, each with a date and filename. Use it to check medication changes, dates, units, negation, and uncertain information. Reference summaries and facts are used for scoring. The model sees only the chart text.
- **source-sha256.json** records the 720 frozen source hashes. **run-metadata.json** identifies the model, prompt variant, context, and runtime settings.

ROUGE and lexical fact coverage help compare outputs. A valid citation ID means the ID was available in the prompt. Read the cited passage to judge whether it supports the claim. These charts test text summarization and retrieval.
