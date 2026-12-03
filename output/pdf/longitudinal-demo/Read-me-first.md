# Longitudinal demo record MS-26017

This package contains fabricated patient records for demonstration. The separate source documents use a single fictional record ID.

## Load the record

1. Extract the ZIP. In MediSummarize, open **Records** and create `MS-26017 | Longitudinal review`.
2. Open **Choose files** and select every file under `source_documents`. Click **Upload 17 files**. Keep this guide outside the record.
3. Wait for **Text ready**. Use **Review text** to check the 17 uploads and the source pages listed below. Click **Extract text** if a file is still waiting.
4. Click **Generate summary** once the documents are ready. Check a medication, allergy, or lab claim by clicking its citation and then **Open source page**. Export as JSON or text when ready.

The ZIP delivers source files for the file picker. Extract it before uploading the documents. With mock generation active, use the record to show ingestion, OCR, evidence navigation, and export. Use a live provider to assess the summary itself.

## What to open during the demo

| Feature | File and what to look for |
| --- | --- |
| Medication chronology | `2026-03-20_medication-reconciliation.pdf` documents the switch from amlodipine to losartan. Compare it with the February increase in `2026-02-10_blood-pressure-review.txt`. |
| Multiple PDF pages | `2026-05-22_urgent-care-encounter.pdf`. Page 1 covers presentation and initial observations. Page 2 records repeat vital signs and disposition. |
| Reported allergy and adverse effect | `2026-06-09_allergy-reconciliation.pdf` records patient-reported penicillin hives. It separately records earlier ankle swelling as a suspected amlodipine side effect. |
| Printed image OCR | `2026-07-17_chemistry-report-scan.png` should show `ocr`. Compare creatinine 1.01 mg/dL and potassium 4.6 mmol/L with **Original**. |
| Scanned PDF OCR | `2026-09-09_vital-signs-scan.pdf` is image-only and should show `ocr`. Compare the first reading of 137/84 mmHg and the repeat of 134/82 mmHg with the scan. |
| Latest status | `2026-11-23_latest-office-visit.txt` documents 126/78 mmHg, losartan 50 mg once daily, and denial of chest pain, shortness of breath, dizziness, and ankle swelling. |

## Answer key for a live summary

| Question | Source-backed answer |
| --- | --- |
| What medication is currently active? | Losartan 50 mg once daily as of 23 November. Amlodipine 5 mg was increased to 10 mg in February and stopped on 20 March. |
| Why did the medication change? | Bilateral ankle swelling occurred after the amlodipine increase. The clinician recorded it as a suspected side effect. It had resolved by 14 April. |
| What allergy is documented? | Penicillin with hives, reported on 9 June. Exact product and date are unknown. The January record did not document an allergy history. |
| What happened in urgent care? | Brief lightheadedness on standing. The cause was unconfirmed. The patient denied fainting and chest pain. No medication change was recorded, and no recurrence was reported at follow-up. |
| Was the current medicine ever interrupted? | Three missed doses during an August refill delay. Losartan was resumed at the same dose on 22 August. |
| How did the recorded blood pressure change? | 156/94 mmHg at January intake, 132/82 in April, 128/78 in October, and 126/78 at the latest November visit. |
| What were the main lab trends? | Creatinine 0.92, 0.97, 1.01, and 1.00 mg/dL in January, April, July, and November. Potassium 4.2, 4.4, 4.6, and 4.5 mmol/L on the same dates. HbA1c 5.8% in January and 5.7% in November. |

When reviewing the summary, follow the citation for each important claim. Missing retrieved details are worth noting separately from facts the summary states incorrectly. Preserve dates, negation, and uncertainty when checking claims.
