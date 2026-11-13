"""Generate the portable Kaggle notebook from the versioned experiment modules."""
import json
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
cells = []


def markdown(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.splitlines(True)})


def code(text):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": text.splitlines(True)})


def write_notebook(filename):
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "version": "3.11"}}, "nbformat": 4, "nbformat_minor": 5}
    for index, cell in enumerate(cells):
        cell["id"] = f"cell-{index}-" + hashlib.sha256("".join(cell["source"]).encode()).hexdigest()[:8]
    (HERE / filename).write_text(json.dumps(notebook, indent=2), encoding="utf-8")
    print(f"Wrote {filename} with {len(cells)} cells")


MODULES = {name: (HERE / name).read_text(encoding="utf-8") for name in ("metrics.py", "audit.py", "run_experiment.py")}
MODULE_CELL = (
    "# Write the same audited modules kept in the repository.\n"
    f"MODULES = {MODULES!r}\n"
    "for name, source in MODULES.items():\n    (WORK / name).write_text(source, encoding='utf-8')\n"
)
REVIEW_CELL = (
    "REVIEW = WORK / 'manual-review.json'\n"
    f"REVIEW.write_text({(HERE / 'manual-review.json').read_text(encoding='utf-8')!r}, encoding='utf-8')\n"
)


markdown("""# MediSummarize: handwritten word OCR experiment
Compare Tesseract, pretrained TrOCR-small, and TrOCR-small fine-tuned on RxHandBD v3.

**This notebook has been prepared, not GPU-executed.** It does not establish full-page handwriting recognition or clinical correctness.

1. In Kaggle create a notebook, enable Internet and a GPU, then import this notebook.
2. Run installation once and restart the kernel before continuing.
3. Run the archive setup cell. If the publisher download returns HTTP 403, attach the verified local archive as a private Kaggle dataset using the `RxHandBD-ML.bin` copy described in the README, then rerun setup.
4. Run the audit cell. It applies the saved review of 50 training labels and eight flagged pairs, excluding five training crops while preserving the evaluation sets.
5. Run validation baselines; train for three epochs, selecting the checkpoint by validation CER.
6. Freeze settings, then enable the final test cell once. Download all output files, including predictions, audit, environment, and the model checkpoint.

Dataset: Md Masudul Islam, RxHandBD v3, DOI [10.17632/dsb5r6vskg.3](https://data.mendeley.com/datasets/dsb5r6vskg/3), CC BY 4.0. Model: [Microsoft TrOCR-small handwritten](https://huggingface.co/microsoft/trocr-small-handwritten), already fine-tuned on IAM. Keep their attribution and model license with exported weights. No API token or commercial model service is required.
""")
code('''%pip install "transformers==4.57.6" "accelerate==1.12.0" "sentencepiece==0.2.1" "pytesseract==0.3.13" "Pillow>=11,<13"
!apt-get update -qq && apt-get install -y -qq tesseract-ocr tesseract-ocr-eng
''')
markdown("Restart the kernel after installation. Kaggle supplies PyTorch; do not replace its CUDA build unnecessarily.")
code('''from pathlib import Path
import hashlib, json, shutil, subprocess, sys, urllib.request
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError

WORK = Path('/kaggle/working/medisummarize-ocr')
WORK.mkdir(parents=True, exist_ok=True)
expected = 'c6371c0a3a89301c0b6b2eac1d2d49f6f3d8e559a7a71b338655dde0a6a63b51'

def verify_archive(path):
    with path.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    if digest != expected:
        raise ValueError(f'Wrong archive or incomplete download: {path}. Attach the verified original file.')

mounted = [
    path for pattern in ('RxHandBD-ML.bin', 'RxHandBD-ML.zip')
    for path in Path('/kaggle/input').rglob(pattern) if path.is_file()
]
if len(mounted) > 1:
    raise ValueError('Attach just one RxHandBD archive, then rerun this cell.')

ARCHIVE = mounted[0] if mounted else WORK / 'RxHandBD-ML.zip'
if ARCHIVE.is_file():
    verify_archive(ARCHIVE)
else:
    URL = 'https://data.mendeley.com/public-files/datasets/dsb5r6vskg/files/98acd360-ba4c-45d0-b614-5d66f4deee47/file_downloaded'
    try:
        with TemporaryDirectory(dir=WORK) as temp:
            download = Path(temp) / ARCHIVE.name
            with urllib.request.urlopen(URL, timeout=60) as response, download.open('wb') as output:
                shutil.copyfileobj(response, output)
            verify_archive(download)
            download.replace(ARCHIVE)
    except (HTTPError, URLError, TimeoutError) as error:
        raise RuntimeError(
            f'Publisher download failed ({error}). Attach the local RxHandBD-ML.bin '
            'as a private Kaggle dataset through Add Input, then rerun this cell.'
        ) from None
print(f'Verified official RxHandBD v3 ML archive: {ARCHIVE}')
''')
code(MODULE_CELL)
code(REVIEW_CELL)
code('''import torch, transformers
print('GPU available:', torch.cuda.is_available())
assert torch.cuda.is_available(), 'Enable a Kaggle GPU before training'
environment = {'torch': torch.__version__, 'transformers': transformers.__version__, 'gpu': torch.cuda.get_device_name(0)}
(WORK / 'environment.json').write_text(json.dumps(environment, indent=2))
(WORK / 'pip-freeze.txt').write_text(subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True))
AUDIT = WORK / 'audit'
subprocess.run([sys.executable, str(WORK/'audit.py'), '--archive', str(ARCHIVE), '--out', str(AUDIT), '--review', str(REVIEW)], check=True)
''')
markdown("The reviewed manifest contains 4,012 training crops, 446 validation crops, and 1,115 test crops. The audit outputs include the review decisions and exclusions. You can rerun the baseline cell after an interruption. It verifies and reuses finished validation results for this manifest.")
code('''OUT = WORK / 'run-reviewed-v2'
BASE = [sys.executable, str(WORK/'run_experiment.py'), '--archive', str(ARCHIVE), '--manifest', str(AUDIT/'manifest.csv'), '--out', str(OUT)]
subprocess.run(BASE + ['--phase', 'baseline'], check=True)
''')
code('''# Start with batch size 4 and effective batch size 16. On out-of-memory, use batch size 2 and accumulation 8.
# Keep the same final settings for all scored runs; record any exploratory changes.
subprocess.run(BASE + ['--phase', 'train', '--epochs', '3', '--batch-size', '4', '--accumulation', '4'], check=True)
''')
markdown("Review training-history.json and validation predictions. Freeze preprocessing, decoding, and training settings. Do not choose settings by test performance. The final cell evaluates all three systems on the same held-out official test images; the script refuses to overwrite existing result files.")
code('''RUN_FINAL_TEST = False  # Enable once after settings are frozen; do not use test scores to tune the model.
if RUN_FINAL_TEST:
    subprocess.run(BASE + ['--phase', 'test'], check=True)
else:
    print('Final test not run. Validation results are not final test results.')
''')
code('''# Export only aggregate result JSON to the app. Keep raw predictions for your report/error review.
results = [json.loads(p.read_text()) for p in OUT.glob('*-test.json')]
if results:
    (WORK/'experiment-results.json').write_text(json.dumps({'schema_version': 1, 'runs': results}, indent=2))
    print('Download experiment-results.json plus the entire run-reviewed-v2 and audit folders.')
else:
    print('No final test results to export yet.')
''')
write_notebook("MediSummarize_Handwriting_Kaggle.ipynb")

cells.clear()
markdown("""# Corrected pretrained TrOCR comparison

Attach your existing `hamzasiddiqui0/handwriting` dataset in Kaggle, then enable **Internet** and **GPU T4 x2** under **Session options**. Choose **Run All**. This notebook only runs the corrected pretrained comparison on the 1,115 official test crops.

When it finishes, download **`pretrained-corrected-results.zip`** from **Output → /kaggle/working**. The ZIP contains the score JSON and predictions CSV.
""")
code('''from pathlib import Path
import hashlib
import subprocess
import sys
import zipfile
from importlib.metadata import PackageNotFoundError, version

WORK = Path('/kaggle/working/pretrained-correction')
WORK.mkdir(parents=True, exist_ok=True)
archives = [path for path in Path('/kaggle/input').rglob('RxHandBD-ML.*') if path.suffix in {'.bin', '.zip'} and path.is_file()]
if len(archives) != 1:
    raise ValueError('Use Add Input to attach your handwriting dataset containing one RxHandBD-ML.bin or RxHandBD-ML.zip file.')
ARCHIVE = archives[0]
with ARCHIVE.open('rb') as source:
    archive_hash = hashlib.file_digest(source, 'sha256').hexdigest()
if archive_hash != 'c6371c0a3a89301c0b6b2eac1d2d49f6f3d8e559a7a71b338655dde0a6a63b51':
    raise ValueError('Attach the same RxHandBD archive used in the completed run.')

subprocess.run([sys.executable, '-c', 'import torch; assert torch.cuda.is_available(), "Select GPU T4 x2 under Session options."'], check=True)
for package, expected_version in {'transformers': '5.20.2', 'Pillow': '13.0.0', 'sentencepiece': '0.2.2'}.items():
    try:
        installed_version = version(package)
    except PackageNotFoundError:
        installed_version = None
    if installed_version != expected_version:
        subprocess.run([sys.executable, '-m', 'pip', 'install', f'{package}=={expected_version}'], check=True)
''')
code(MODULE_CELL + REVIEW_CELL)
code('''AUDIT = WORK / 'audit'
manifest = AUDIT / 'manifest.csv'
expected_manifest = 'e33b9f2affd7ffb4ab682c9155855f8ac33106c0a9b10613532a4045d58a5492'
if not manifest.is_file() or not (AUDIT / 'audit.json').is_file():
    subprocess.run([
        sys.executable, str(WORK / 'audit.py'), '--archive', str(ARCHIVE),
        '--out', str(AUDIT), '--review', str(REVIEW),
    ], check=True)
if hashlib.sha256(manifest.read_bytes()).hexdigest() != expected_manifest:
    raise ValueError('The reviewed split differs from the completed run. Share this error before evaluating.')

OUT = WORK / 'test'
result = OUT / 'Pretrained TrOCR-small-test.json'
predictions = OUT / 'Pretrained TrOCR-small-test-predictions.csv'
if not result.is_file():
    subprocess.run([
        sys.executable, str(WORK / 'run_experiment.py'), '--archive', str(ARCHIVE),
        '--manifest', str(manifest), '--out', str(OUT), '--phase', 'test', '--engine', 'pretrained',
    ], check=True)

bundle = WORK.parent / 'pretrained-corrected-results.zip'
with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED) as output:
    for path in (result, predictions):
        output.write(path, path.name)
print(f'Done. Download {bundle.name} from the Output pane.')
''')
write_notebook("MediSummarize_Pretrained_Only_Kaggle.ipynb")
