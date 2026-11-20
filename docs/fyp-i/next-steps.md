# Where to proceed from here

The real-model summarization comparison and the handwritten word-recognition experiment are complete. Rehearse the full browser workflow and use the updated submission package.

## Completed handwriting experiment

The official RxHandBD v3 ML archive is verified locally. The notebook applies the completed review of 50 training labels and eight flagged pairs. Its reviewed split contains 4,012 training, 446 validation, and 1,115 test crops.

The verified test comparison measured 34.33% character error rate for fine-tuned TrOCR, 63.71% for pretrained TrOCR, and 78.32% for Tesseract. The [report section](../../experiments/handwriting/results-2026-11-14.md) records the full results. Import the [three-run results file](../../output/fyp-i/evaluation/OCR_Kaggle_verified-results.json) on the app's **Experiments** page.

## Start the existing application

From `D:\fyp` in PowerShell:

```powershell
.\scripts\start-demo.ps1
```

Open http://localhost:5173. Create a fictional demonstration account. Create Case A and upload the three files from `data/synthetic/case_a_longitudinal/`. Extract and review text, generate a summary, then follow a citation and open its source page. Mock output is expected with the present configuration.

## Reproduce or extend the summarization experiment

The [Kaggle notebook](../../experiments/summarization/MediSummarize_Summarization_Kaggle.ipynb) contains the fixed synthetic cases and evaluator. The [verified evidence](../../output/fyp-i/evaluation/README.md) records the run settings, measured results and limitations.

Use the [GPU setup guide](gpu-demo.md) to run Qwen2.5-7B through the app and prepare saved outputs for the defense. Run the [follow-up Kaggle notebook](../../experiments/summarization/MediSummarize_Summarization_Followup_Kaggle.ipynb) to reproduce the format and citation checks on the original cases.

The JSON contains generation/retrieval duration, prompt version, input size, provider, case split and scores. Mock or malformed output remains excluded. Keep raw outputs, review claim support against source text, report failures, and avoid drawing clinical conclusions from lexical overlap or citation IDs alone.

For semantic retrieval, the optional backend extra now exists:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -e ".[embeddings]"
```

Select an appropriate embedding model, check its license/download size, configure `EMBEDDING_PROVIDER=sentence_transformers` and `EMBEDDING_MODEL`, and re-extract/reindex records. Existing vectors cannot be mixed with a different model or dimension. Keep a lexical-baseline comparison. No encoder choice or quality result is assumed by this package.

## Submit the prepared documents

Use the final report, SRS, SDS and defense slides under `output/fyp-i/`. The final report and slides include the measured OCR and summarization results. Use the documented browser rehearsal for the defense.

Follow `submission-checklist.md` for the remaining demonstration and submission items. The expanded research plan is in `docs/fyp-ii-roadmap.md`.
