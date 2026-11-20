# Set up live generation for the FYP I defense

Run Ollama and MediSummarize on the same GPU PC when you have access to its desktop. Allow 10–20 minutes when Ollama and the model are already installed, or about 30–60 minutes for a fresh setup. Model download speed, lab access, and software installation permissions can add time.

## 1. Load the model on the GPU PC

Install [Ollama for Windows](https://docs.ollama.com/windows) or follow the [Ollama Linux instructions](https://docs.ollama.com/linux). In a new terminal on the GPU machine, run:

```text
ollama pull qwen2.5:7b
ollama run qwen2.5:7b "Reply with OK and nothing else."
ollama ps
```

The quantized model is about 4.7 GB. Check the `PROCESSOR` column from `ollama ps` for GPU use. Keep Ollama running during the demo. [Qwen2.5 7B model](https://ollama.com/library/qwen2.5:7b) · [Ollama troubleshooting](https://docs.ollama.com/troubleshooting)

## 2. Set up MediSummarize

On Windows, install Git, Python 3.11 or newer, and Node.js 22.12 or newer. For the default image OCR, install Tesseract and put it on PATH. To demo the trained handwriting model, follow the TrOCR setup below. On a fresh checkout, run the following in PowerShell.

```powershell
git clone https://github.com/hmzv/medisummarize.git
cd medisummarize
python scripts/write_local_env.py
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -e .\backend
npm ci --prefix frontend
```

The environment script creates a local SQLite configuration and a random secret. For an existing checkout, update the repository and keep the current `.env`. Set these values in the repository-root `.env`, replacing existing entries with the same names:

```dotenv
GENERATION_PROVIDER=openai_compatible
GENERATION_BASE_URL=http://127.0.0.1:11434/v1
GENERATION_MODEL=qwen2.5:7b
GENERATION_STRUCTURED_OUTPUT=true
GENERATION_TIMEOUT_SECONDS=180
GENERATION_MAX_OUTPUT_TOKENS=1200
```

From the repository root on Windows, run:

```powershell
.\scripts\start-demo.ps1
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/generation
```

If the backend was already running, stop that backend process and run the startup script again so it reads the updated configuration. Look for `status: ok`, `provider: openai_compatible` and `is_mock: false`. Open [MediSummarize](http://localhost:5173), register a demo account, upload the [fictional Case A files](../../data/synthetic/case_a_longitudinal/), and click **Generate summary** after extraction. Open a citation and verify that it displays the supporting source passage. Export the JSON and confirm it includes `is_mock: false` and `generation_model: qwen2.5:7b`. [Ollama OpenAI-compatible API](https://docs.ollama.com/api/openai-compatibility)

### If your PC runs the app and the GPU machine runs Ollama

Use the lab's internal inference endpoint or an SSH connection approved by the lab. For SSH, keep Ollama listening on the GPU machine's loopback address. From your PC, open a tunnel with your assigned account and host:

```text
ssh -N -L 11435:127.0.0.1:11434 YOUR_LAB_USER@YOUR_GPU_HOST
```

Keep that terminal open. In MediSummarize's `.env` on your PC, use `GENERATION_BASE_URL=http://127.0.0.1:11435/v1`, restart the backend, and repeat the health and browser checks. The same PowerShell application setup applies to your PC. A Linux GPU host only needs to run Ollama in this arrangement.

### Use the trained TrOCR model for OCR

1. Install Tesseract and put it on PATH. Copy the full Kaggle `run-reviewed/best-checkpoint` folder into `data/runtime/trocr/best-checkpoint`. The model weights, processor, tokenizer, and configuration travel together.
2. Activate the backend virtual environment. On the GPU PC, install a CUDA-enabled PyTorch 2.11 wheel that matches the machine using the [official PyTorch wheel instructions](https://pytorch.org/get-started/previous-versions/). Then run `python -m pip install -e "./backend[trocr]"` from the repository root.
3. Add the following settings to the repository-root `.env` and restart the backend. Use `TROCR_DEVICE=cpu` if the laptop runs the backend without CUDA. TrOCR runs on the FastAPI backend host, independently of the Ollama host.

```dotenv
OCR_PROVIDER=auto
TROCR_CHECKPOINT_DIR=./data/runtime/trocr/best-checkpoint
TROCR_DEVICE=auto
```

4. Extract a fictional printed scan and a separate handwritten word crop. Open the extracted text to see the engine used. The label is `ocr` for Tesseract or `trocr` for TrOCR. Previously uploaded documents use the current setting when you click **Extract text** again. Text files and PDF pages with an adequate text layer are read directly.

Automatic mode uses Tesseract for full-page scans and for small crops it can read confidently. It tries the trained TrOCR checkpoint when the image looks like a short crop and Tesseract struggles. If TrOCR is unavailable or reads no text, the app shows the Tesseract result with a warning. This is a heuristic and can misroute some crops. The [held-out evaluation](../../experiments/handwriting/results-2026-11-14.md) measured cropped handwritten prescription words. Check the extracted words and digits against the source before generating a summary.

Set `OCR_PROVIDER=tesseract` to use Tesseract for all OCR or `OCR_PROVIDER=trocr` to force the trained checkpoint. Restart the backend after changing the setting. Full-page handwriting is experimental in forced TrOCR mode.

## 3. Prepare saved output for the defense

Before the defense, generate summaries for a few fictional records on the GPU. Export the JSON and keep the corresponding source documents. During the defense you can open an existing summary for a prepared record in the same MediSummarize workspace, or open an export on your PC. Label it **Previously generated with Qwen2.5-7B** and show the model, sources, and generation date. The [verified Kaggle examples](../../output/fyp-i/evaluation/follow-up/structured/latest.json) are available for offline review as well.

### Import the prepared demo ZIP

1. Update MediSummarize, stop any older backend process, then run `scripts/start-demo.ps1` to apply the migration and start the app.
2. Sign in, open **Records**, and click **Import demo ZIP**. Choose [MediSummarize_Saved_Demo.zip](../../output/fyp-i/MediSummarize_Saved_Demo.zip). Keep it zipped.
3. Open **Demo A**, **Demo D**, or **Demo E**. Each record opens its saved summary with the **Previously generated** label and the original Qwen model and date. Click a citation, then **Open source page** to verify the included text.

The ZIP carries six fictional text documents and three saved Qwen2.5-7B summaries from the verified Kaggle follow-up. Import and review work offline after app setup and use the local CPU. Reimporting the same bundle reuses the existing records. Uploading, deleting, or re-extracting a source invalidates its saved summary. To restore the original example after edits, remove that demo record before importing the ZIP again. Use **Regenerate summary** when you want to run the configured provider against the current record.

To rebuild the supplied ZIP locally, run `python scripts/build_saved_demo.py` from the repository root. It reads the archived Kaggle results and verifies the cited passages against the included source files.
