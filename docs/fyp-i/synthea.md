# Generate patient records with Synthea

Synthea simulates visits, diagnoses, medications, allergies, and test results over time. The converter in this repository turns its CSV export into one dated text file per encounter. You can upload those files to MediSummarize or run the evaluation script on the full batch. Generating and converting the records requires no GPU or language model. [Synthea documentation](https://github.com/synthetichealth/synthea/tree/v3.4.0)

## 1. Generate the source records

Install Java 17 or newer and Python 3.11 or newer. Download `synthea-with-dependencies.jar` from the [Synthea v3.4.0 release](https://github.com/synthetichealth/synthea/releases/tag/v3.4.0). From the repository root in PowerShell, save the JAR as `data/runtime/synthea/synthea-v3.4.0.jar`, then run:

```powershell
java -jar data/runtime/synthea/synthea-v3.4.0.jar -s 42026 -cs 42026 -r 20261202 -p 100 --exporter.years_of_history=2 --exporter.fhir.export=false --exporter.csv.export=true --exporter.csv.include_quality_of_life_observations=false --exporter.baseDirectory=data/runtime/synthea/export Massachusetts
```

This asks Synthea for a population of 100 and exports up to two years of records. Increase `-p` for a bigger pool. Use a fresh export directory for each run. Record the Synthea version, both seeds, the reference date, and the export settings for any dataset you use in an evaluation. Record the location too, since it affects the simulated population.

## 2. Build charts for MediSummarize

```powershell
python scripts/convert_synthea.py --csv-dir data/runtime/synthea/export/csv --out data/runtime/synthea/charts --patients 30 --min-encounters 3 --min-span-days 90
```

This keeps 30 charts with at least three encounters spanning at least 90 days and at least one recorded clinical fact. If too few charts qualify, generate a larger pool. Omit `--patients` to convert every eligible chart. The converter reads Synthea's encounters, conditions, medications, observations, procedures and allergies tables. It omits names and contact fields. Each `SYN-…` folder contains the text notes for one patient.

- For a browser demo, create a record in **Records** and upload the `.txt` files from one `SYN-…` folder through **Documents**. Generate a summary using the provider configured in the app.
- For batch evaluation, use the manifest and chart folders together. `reference-facts.csv` lists automatically sampled facts with their encounter file and original CSV row. `source-sha256.json` records the note hashes, and `manifest.json` records the source CSV hashes and selection criteria.

## 3. Run a batch comparison

After following the [application setup](../../README.md#quick-start-windows--powershell), use the backend Python environment from the repository root:

```powershell
.ackend\.venv\Scripts\python.exe scripts/evaluate.py --dataset-dir data/runtime/synthea/charts --variant structured
```

The script uses the configured generation provider and prints the results folder. It compares retrieved passages with all chart passages using the same model and output schema. Mock runs are suitable for checking the workflow. For a measured comparison, configure a real provider and check the context budget against the longest chart. Generate independent populations for development and held-out evaluation, and keep their manifests and settings with the results.

The reference facts come directly from modeled events and need review before they are used to grade summary quality. The generated text has a uniform layout and uses the simulator's chosen population, so this workflow is suited to testing retrieval and summary generation on larger charts. The earlier pilot, the curated 30-case comparison, and the handwriting benchmark have their own inputs and results.
