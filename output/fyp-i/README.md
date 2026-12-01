# MediSummarize AI FYP I package

Project code **CS-FYP-1019**. Supervisor **Dr. Muhammad Yaseen Khan**. Updated **2 December 2026**.

The three editable Word documents follow the supplied template structures. The Final Report and defense PowerPoint include the verified handwriting and summarization results. Refresh Word fields after edits (Ctrl+A, F9).

The ZIP includes the application source, public configuration, sample cases, Kaggle notebooks, Word documents, slides, evaluation evidence, and a SHA-256 file manifest.

To run from the existing workspace, use `scripts/start-demo.ps1`, then open http://localhost:5173. Setup from a clean checkout is in README.md at the repository root.

See [evaluation evidence](evaluation/README.md) for the original real-model comparison, the verified follow-up on the same cases, and the earlier mock dry run. The local browser demo defaults to labeled mock generation.

Use the [30-case evaluation guide](longitudinal-evaluation-30/START_HERE.md) for the curated comparison on longer records. The [Synthea workflow](../../docs/fyp-i/synthea.md) prepares larger batches of simulated charts for upload and evaluation.

The app uses Tesseract for printed scans. With the trained checkpoint installed and automatic OCR enabled, it can try TrOCR on likely handwritten crops. The [handwriting benchmark](../../experiments/handwriting/results-2026-11-14.md) evaluates cropped words. Open **System → Evaluation results** to see the measured runs in the app.

The complete browser upload-to-export rehearsal remains open. The [GPU setup guide](../../docs/fyp-i/gpu-demo.md) covers real generation through the app button and a saved-output fallback for the defense.

The [saved demo ZIP](MediSummarize_Saved_Demo.zip) restores three fictional cases with their saved Qwen summaries. In the updated app, open **Records → Import demo ZIP** and select the ZIP as-is.
