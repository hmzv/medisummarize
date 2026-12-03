# Five longitudinal records for MediSummarize

These are fabricated patient charts for a demonstration. Each patient folder contains 12 records dated January through November 2026.

## Files

- **MediSummarize_Longitudinal_Patients_Input.zip** contains all 60 dated text documents and their manifest. Extract it to inspect the source files or upload one patient manually.
- **MediSummarize_Longitudinal_Demo_Kaggle.ipynb** contains the source dataset and the complete generation workflow.
- **generate_summaries.py** is the standalone Python version of the Kaggle workflow. The notebook already includes it.

## Kaggle

1. Import **MediSummarize_Longitudinal_Demo_Kaggle.ipynb** into Kaggle as a notebook.
2. In **Session options**, choose **GPU T4 x2** and turn **Internet** on. The input dataset is embedded in the notebook.
3. Click **Run All**. The first run downloads Ollama and the approximately 4.7 GB Qwen2.5-7B model. It then generates and checks one summary per patient using that patient's full chart. This is an inference run.
4. Wait for five case IDs to show **ready** and for the final path to print.
5. Download **MediSummarize_Longitudinal_Saved_Demo.zip** from the notebook's output files or the last cell. If you want to keep it on Kaggle after the session ends, save a notebook version with its outputs.

The notebook checks that the source bytes match the input manifest and that every generated claim cites an ID from its own chart. It caches each validated result in the working session, so rerunning the generation cell can reuse completed cases. Check the claims against the cited text during review.

For the standalone script, place the input ZIP in the current directory or provide its path with `--input`:

```bash
python generate_summaries.py --input /path/to/MediSummarize_Longitudinal_Patients_Input.zip
```

## Import into MediSummarize

1. Open **Records → Import demo ZIP**.
2. Choose **MediSummarize_Longitudinal_Saved_Demo.zip** from Kaggle. Keep the output zipped.
3. Open one of the five imported records. The summary appears under **Summary & evidence** with **Previously generated** and the original model name and date.
4. Click a citation, choose **Open source page**, and compare the claim with the dated document. Saved summaries and their source files can be opened offline after the app is set up.

The input ZIP and the saved demo ZIP have different purposes. If you share the saved demo ZIP for review, keep it intact so its source checksums can be verified. The notebook uses text documents because the current saved demo importer restores UTF-8 sources. For a live OCR demonstration, use a separate record and the scanned examples from the source dataset.

## What to check

| Record | Key checks in the original sources |
| --- | --- |
| MS-26021 — Diabetes | January HbA1c 8.2% and November HbA1c 6.9%. Immediate-release metformin was discontinued in March after suspected GI intolerance. Extended-release metformin 1,000 mg with the evening meal remains active. The antibiotic that caused the reported rash is unspecified. |
| MS-26022 — Respiratory | Budesonide and as-needed albuterol remain active. Fluticasone was discontinued after hoarseness. February and September **pre-bronchodilator** FEV1 are 2.48 L and 2.78 L. The September report has no post-bronchodilator result. |
| MS-26023 — Anemia | February hemoglobin 9.8 g/dL and November 12.5 g/dL. Ferrous sulfate was stopped in October. Reported latex hives and suspected iron-related constipation are distinct. The cause of heavier bleeding remains uncertain. |
| MS-26024 — Migraine | Propranolol was discontinued in April. Topiramate and as-needed sumatriptan remain active. Allergy history is still uncertain. The suspected propranolol intolerance is a separate entry. |
| MS-26025 — Thyroid | Levothyroxine 75 mcg every morning remains active after the older 50 mcg entry was superseded. TSH changed from 8.6 mIU/L in January to 2.9 mIU/L in October. Adhesive itching was reported as a contact reaction. |
