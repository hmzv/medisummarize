"""Bundle the existing summarization harness and synthetic cases for Kaggle."""

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = Path(__file__).with_name("MediSummarize_Summarization_Kaggle.ipynb")
FOLLOW_UP_NOTEBOOK = NOTEBOOK.with_name("MediSummarize_Summarization_Followup_Kaggle.ipynb")


def source_bundle():
    fixtures = ROOT / "data/synthetic"
    manifest = fixtures / "manifest.json"
    files = [ROOT / "scripts/evaluate.py", manifest]
    files.extend((ROOT / "backend/app").rglob("*.py"))
    for case in json.loads(manifest.read_text(encoding="utf-8"))["cases"]:
        for filename in case["files"] + case.get("companion_files", []):
            files.append(fixtures / case["slug"] / filename)

    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for path in sorted(set(files)):
            entry = ZipInfo(path.relative_to(ROOT).as_posix())
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    return buffer.getvalue()


def write_notebook(*, follow_up=False):
    bundle = source_bundle()
    variants = ("structured", "timeline") if follow_up else ("original",)
    filename = "medisummarize-rag-followup-results.zip" if follow_up else "medisummarize-rag-results.zip"
    cells = [
        ("markdown", FOLLOW_UP_INTRO if follow_up else INTRO),
        ("code", f"SOURCE_BUNDLE = {base64.b64encode(bundle).decode('ascii')!r}\n" + SETUP),
        ("code", START_MODEL),
        ("code", f"VARIANTS = {variants!r}\nOUTPUT_FILENAME = {filename!r}\n" + EVALUATE),
    ]
    notebook = {"cells": [], "metadata": {"kernelspec": {
        "display_name": "Python 3", "language": "python", "name": "python3",
    }}, "nbformat": 4, "nbformat_minor": 5}
    for index, (kind, source) in enumerate(cells):
        cell = {"id": f"cell-{index}", "cell_type": kind, "metadata": {}, "source": source.splitlines(True)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        notebook["cells"].append(cell)
    path = FOLLOW_UP_NOTEBOOK if follow_up else NOTEBOOK
    path.write_text(json.dumps(notebook, indent=2) + "\n", encoding="utf-8")


INTRO = """# MediSummarize FYP I summarization comparison

In Kaggle, open **Session options**, set **Accelerator** to **GPU T4 x2**, turn **Internet** on, and click **Run All**. The synthetic cases are included. The notebook downloads Qwen2.5-7B Instruct and generates summaries using its existing weights.

The same model summarizes each case twice. It receives retrieved excerpts in one run and the full record text in the other. The evaluation writes 12 held-out outputs and 6 development outputs. The number of reportable results depends on whether the model returns valid structured summaries.

When the last cell prints **Done**, download `medisummarize-rag-results.zip` from **Output → /kaggle/working**. It includes raw responses, scores, run settings, and the server log.
"""

FOLLOW_UP_INTRO = """# MediSummarize summarization follow-up

Set **Accelerator → GPU T4 x2**, turn **Internet** on, and click **Run All**. The notebook uses the same Qwen2.5-7B model and synthetic cases as the original pilot.

Both versions enforce the summary schema and use the same short IDs for the same source passages. The retrieval condition selects passages and the full-record baseline gets all passages. The second version also asks the model to preserve dated changes.

When the last cell prints **Done**, download `medisummarize-rag-followup-results.zip` from **Output → /kaggle/working**. The ZIP contains one results folder per version. These runs check changes on the original cases. An independent comparison needs fresh held-out cases.
"""

SETUP = '''# 1. Check the GPU and prepare the bundled evaluation files.
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

GPU = subprocess.check_output([
    'nvidia-smi', '--query-gpu=name,driver_version,memory.total', '--format=csv,noheader',
], text=True).strip()
print('Kaggle GPU:', GPU)

WORK = Path('/tmp/medisummarize-fyp1-rag')
PROJECT = WORK / 'project'
WORK.mkdir(parents=True, exist_ok=True)
source_bytes = base64.b64decode(SOURCE_BUNDLE)
with zipfile.ZipFile(io.BytesIO(source_bytes)) as archive:
    archive.extractall(PROJECT)

PYTHON = sys.executable
DEPENDENCIES = WORK / 'python-dependencies'
subprocess.run([
    PYTHON, '-m', 'pip', 'install', '--disable-pip-version-check',
    '--target', str(DEPENDENCIES), '--upgrade',
    'httpx==0.28.1', 'numpy==2.2.6', 'pydantic-settings==2.10.1',
    'SQLAlchemy==2.0.41', 'zstandard==0.23.0',
], check=True)
PYTHON_ENV = {**os.environ, 'PYTHONPATH': str(DEPENDENCIES)}
print('Evaluation files and Python dependencies are ready.')
'''

START_MODEL = '''# 2. Start Ollama and load the public 7B model on the GPU.
OLLAMA_RELEASE = 'v0.40.19'
ASSET = 'ollama-linux-amd64.tar.zst'
ASSET_SHA256 = '8eb99f9dd91c82f4c51a2c891415bfbdf07bd43f627d82514c47dfd613d2070f'
RUNTIME = WORK / 'ollama'
OLLAMA = RUNTIME / 'bin/ollama'
if not OLLAMA.is_file():
    download = WORK / ASSET
    if not download.is_file():
        partial = download.with_suffix('.part')
        subprocess.run([
            'curl', '--fail', '--location', '--retry', '3', '--output', str(partial),
            f'https://github.com/ollama/ollama/releases/download/{OLLAMA_RELEASE}/{ASSET}',
        ], check=True)
        partial.replace(download)
    with download.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    if digest != ASSET_SHA256:
        download.unlink()
        raise ValueError('Ollama download failed its checksum. Retry this cell.')
    RUNTIME.mkdir(exist_ok=True)
    subprocess.run([PYTHON, '-c', """
import sys, tarfile, zstandard
with open(sys.argv[1], 'rb') as blob:
    with zstandard.ZstdDecompressor().stream_reader(blob) as stream:
        with tarfile.open(fileobj=stream, mode='r|') as archive:
            archive.extractall(sys.argv[2], filter='data')
""", str(download), str(RUNTIME)], env=PYTHON_ENV, check=True)
    download.unlink()

MODEL = 'qwen2.5:7b'
API = 'http://127.0.0.1:11435'
LOG = WORK / 'ollama.log'
SETTINGS = {
    'OLLAMA_HOST': '127.0.0.1:11435',
    'OLLAMA_MODELS': str(WORK / 'models'),
    'OLLAMA_CONTEXT_LENGTH': '8192',
    'OLLAMA_KEEP_ALIVE': '30m',
    'OLLAMA_NUM_PARALLEL': '1',
    'SECRET_KEY': 'synthetic-offline-evaluation-placeholder',
    'DATABASE_URL': 'sqlite:///:memory:',
    'EMBEDDING_PROVIDER': 'hashed_token',
    'GENERATION_PROVIDER': 'openai_compatible',
    'GENERATION_BASE_URL': f'{API}/v1',
    'GENERATION_MODEL': MODEL,
    'GENERATION_TIMEOUT_SECONDS': '300',
    'GENERATION_MAX_OUTPUT_TOKENS': '1200',
}
ENV = {**PYTHON_ENV, **SETTINGS, 'NO_PROXY': 'localhost,127.0.0.1'}

def request_json(path, payload=None, timeout=10):
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(API + path, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)

if 'SERVER' not in globals() or SERVER.poll() is not None:
    with LOG.open('ab') as log_file:
        SERVER = subprocess.Popen([str(OLLAMA), 'serve'], env=ENV, stdout=log_file, stderr=subprocess.STDOUT)
    for _ in range(45):
        try:
            VERSION = request_json('/api/version', timeout=2)['version']
            break
        except (OSError, urllib.error.URLError):
            if SERVER.poll() is not None:
                raise RuntimeError(LOG.read_text(errors='replace')[-3000:])
            time.sleep(1)
    else:
        raise RuntimeError('Ollama did not start. See the log at ' + str(LOG))

print('Downloading Qwen2.5-7B if it is missing. The model is about 4.7 GB.', flush=True)
subprocess.run([str(OLLAMA), 'pull', MODEL], env=ENV, check=True)
request_json('/api/generate', {'model': MODEL, 'prompt': '', 'stream': False}, timeout=240)
MODEL_INFO = next(model for model in request_json('/api/ps')['models'] if model['name'] == MODEL)
if not MODEL_INFO.get('size_vram'):
    raise RuntimeError('Ollama loaded the model without GPU memory. Select GPU T4 x2 and share the log if it persists.')
print(f"Model ready on GPU. Model digest {MODEL_INFO['digest']}")
'''

EVALUATE = '''# 3. Run the paired evaluation and make a downloadable ZIP.
BUNDLE = Path('/kaggle/working') / OUTPUT_FILENAME
BUNDLE.unlink(missing_ok=True)
manifest = PROJECT / 'data/synthetic/manifest.json'
cases = json.loads(manifest.read_text(encoding='utf-8'))['cases']
expected = {(case['id'], case['split'], condition) for case in cases for condition in ('rag', 'non_retrieval')}
outputs = {}
for variant in VARIANTS:
    print(f'Running {variant} comparison.', flush=True)
    subprocess.run([PYTHON, str(PROJECT / 'scripts/evaluate.py'), '--variant', variant], cwd=PROJECT, env=ENV, check=True)
    results = PROJECT / 'data/evaluation/results'
    if variant != 'original':
        results /= variant
    rows = json.loads((results / 'latest.json').read_text(encoding='utf-8'))
    actual = {(row['case_id'], row['split'], row['condition']) for row in rows}
    if len(rows) != len(expected) or actual != expected or any(
        row['is_mock'] or row['model'] != MODEL or row['evaluation_variant'] != variant for row in rows
    ):
        raise ValueError(f'Expected real {variant} outputs for every case in both conditions.')
    outputs[variant] = results
    held_out = [row for row in rows if row['split'] == 'held-out']
    count = sum(row['metrics']['reportable'] for row in held_out)
    print(f'{variant}: {count}/{len(held_out)} held-out outputs are reportable.')

metadata = {
    'model': MODEL,
    'model_license': 'Apache-2.0',
    'model_source': 'https://ollama.com/library/qwen2.5:7b',
    'loaded_model': MODEL_INFO,
    'ollama_version': VERSION,
    'gpu': GPU,
    'source_bundle_sha256': hashlib.sha256(source_bytes).hexdigest(),
    'synthetic_manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
    'context_tokens': int(SETTINGS['OLLAMA_CONTEXT_LENGTH']),
    'max_output_tokens': int(SETTINGS['GENERATION_MAX_OUTPUT_TOKENS']),
    'temperature': 0,
    'evaluation_variants': list(VARIANTS),
    'python_dependencies': subprocess.check_output([
        PYTHON, '-m', 'pip', 'freeze', '--path', str(DEPENDENCIES),
    ], text=True).splitlines(),
}
temporary_bundle = BUNDLE.with_suffix('.tmp')
with zipfile.ZipFile(temporary_bundle, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
    for variant, results in outputs.items():
        for name in ('latest.json', 'latest.csv'):
            destination = name if variant == 'original' else f'{variant}/{name}'
            archive.write(results / name, destination)
    for path in (manifest, LOG):
        archive.write(path, path.name)
    archive.writestr('run-metadata.json', json.dumps(metadata, indent=2))
temporary_bundle.replace(BUNDLE)
print(f'Done. Download {BUNDLE.name}.')
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--follow-up", action="store_true", help="Generate the follow-up notebook with both revised variants.")
    write_notebook(follow_up=parser.parse_args().follow_up)
