# Run the 30-patient Synthea comparison

The completed run is in `MediSummarize_30_Synthea_Evaluation_Results.zip`. Retrieval returned 8 usable summaries and full-chart input returned 2. Both returned usable summaries for the same two charts. This run is archived as a separate experiment.

1. Import `MediSummarize_30_Synthea_Evaluation_Kaggle.ipynb` as a new Kaggle notebook.
2. Set **Accelerator** to **GPU T4 x2** and turn **Internet** on.
3. Click **Run All**. The notebook includes the 30 charts and checks that it loaded the same Qwen2.5-7B model as the first run.
4. Download `MediSummarize_30_Synthea_Evaluation_Results.zip` from the last cell or `/kaggle/working`. Send that ZIP back for the Chapter 6 update.

The notebook runs retrieval and full-chart input on the same 30 patients for 60 attempted summaries. It preserves malformed outputs and reports how many complete pairs were available for scoring. A rerun of the last cell in the same session can reuse completed cases.

## What is in the dataset

The chart ZIP contains 405 notes across 30 patients, with 8–21 notes and eight source-backed reference facts per patient. The reference facts link to the source note and the original CSV row. The notebook uses the reference facts for scoring and only sends the chart text to the model.

The charts came from Synthea 3.4.0 with population and clinician seeds `60127`, a reference date of `2026-12-02`, and up to two years of Massachusetts records. We selected a recent consecutive window spanning at least 90 days for each chart, with a limit of 12,000 source characters. We screened for cases where retrieval supplied fewer passages than full-chart input. The manifest records the settings and source CSV hashes.

Chapter 6 reports the [30-chart curated comparison](../longitudinal-evaluation-30/START_HERE.md). The Synthea references were sampled directly from structured events. The first cohort used curated reference facts.
