"""Read word crops and clean, single-column scans with a local TrOCR checkpoint."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps

from app.core.errors import AppError

_logger = logging.getLogger(__name__)
_inference_lock = Lock()
_MAX_WORDS = 512
_BATCH_SIZE = 8


def _bands(active: np.ndarray, max_gap: int) -> list[tuple[int, int]]:
    positions = np.flatnonzero(active)
    if not len(positions):
        return []
    borders = np.flatnonzero(np.diff(positions) > max_gap + 1) + 1
    return [(int(run[0]), int(run[-1]) + 1) for run in np.split(positions, borders)]


def _ink_mask(gray: Image.Image) -> np.ndarray:
    values = np.asarray(gray)
    if int(values.max()) - int(values.min()) < 16:
        return np.zeros(values.shape, dtype=bool)
    if np.median(values) < 128:
        values = 255 - values
    histogram = np.bincount(values.ravel(), minlength=256)
    cumulative = histogram.cumsum()
    intensity = (histogram * np.arange(256)).cumsum()
    denominator = cumulative * (cumulative[-1] - cumulative)
    numerator = (intensity[-1] * (cumulative / cumulative[-1]) - intensity) ** 2
    score = np.divide(numerator, denominator, out=np.zeros(256), where=denominator > 0)
    mask = values <= min(220, int(score.argmax()))
    mask[mask.mean(axis=1) > 0.85, :] = False
    mask[:, mask.mean(axis=0) > 0.85] = False
    return mask


def single_word_line(image: Image.Image) -> Image.Image | None:
    """Find a compact line that could be a printed or handwritten crop."""
    gray = ImageOps.grayscale(ImageOps.exif_transpose(image))
    gray.thumbnail((900, 900), Image.Resampling.LANCZOS)
    mask = _ink_mask(gray)
    height, width = mask.shape
    # Keep the gap small so a printed scan retains its line breaks after PDF rasterization.
    rows = _bands(mask.sum(axis=1) >= max(2, width // 400), max_gap=max(3, height // 100))
    rows = [(top, bottom) for top, bottom in rows if bottom - top >= 4]
    if len(rows) != 1:
        return None
    (top, bottom), = rows
    words = _bands(mask[top:bottom].any(axis=0), max_gap=max(3, round((bottom - top) * 0.28)))
    if not 1 <= len(words) <= 2:
        return None
    left, right = words[0][0], words[-1][1]
    line = gray.crop((left, top, right, bottom))
    line = line.resize((max(1, round(line.width * 48 / line.height)), 48), Image.Resampling.LANCZOS)
    return ImageOps.expand(line, border=15, fill=int(np.median(np.asarray(gray))))


def _word_crops(image: Image.Image) -> list[list[Image.Image]]:
    source = ImageOps.exif_transpose(image).convert("RGB")
    gray = ImageOps.grayscale(source)
    gray.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    mask = _ink_mask(gray)
    height, width = mask.shape
    line_bands = _bands(mask.sum(axis=1) >= max(2, width // 600), max_gap=max(3, height // 600))
    positions: list[list[tuple[int, int, int, int]]] = []
    for top, bottom in line_bands:
        line_height = bottom - top
        if line_height < 3:
            continue
        line = mask[top:bottom]
        words = []
        for left, right in _bands(line.any(axis=0), max_gap=max(3, round(line_height * 0.23))):
            if int(line[:, left:right].sum()) < max(6, line_height // 2):
                continue
            words.append((left, top, right, bottom))
        if words:
            positions.append(words)
    count = sum(len(line) for line in positions)
    if count > _MAX_WORDS:
        raise AppError(status_code=422, detail="TrOCR found too many word regions. Split the scan into smaller sections.")
    if count == 1:
        return [[source]]

    x_scale, y_scale = source.width / width, source.height / height
    result = []
    for line in positions:
        crops = []
        for left, top, right, bottom in line:
            pad = max(2, round((bottom - top) * 0.12))
            box = (
                int(max(0, left - pad) * x_scale),
                int(max(0, top - pad) * y_scale),
                int(min(width, right + pad) * x_scale),
                int(min(height, bottom + pad) * y_scale),
            )
            crop = source.crop(box)
            crops.append(ImageOps.pad(crop, (512, 512), method=Image.Resampling.LANCZOS, color="white"))
        result.append(crops)
    return result


@lru_cache(maxsize=1)
def _load_checkpoint(checkpoint: Path, requested_device: str):
    if not (checkpoint / "model.safetensors").is_file():
        raise AppError(status_code=503, detail="The TrOCR checkpoint is missing. Copy the full best-checkpoint folder.")
    try:
        import torch
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    except (ImportError, OSError) as error:
        raise AppError(status_code=503, detail="Install the TrOCR backend dependencies with the trocr extra.") from error
    device = ("cuda" if torch.cuda.is_available() else "cpu") if requested_device == "auto" else requested_device
    if device == "cuda" and not torch.cuda.is_available():
        raise AppError(status_code=503, detail="TrOCR is set to CUDA, but this backend cannot access a CUDA GPU.")
    processor = TrOCRProcessor.from_pretrained(str(checkpoint), local_files_only=True)
    model = VisionEncoderDecoderModel.from_pretrained(
        str(checkpoint), local_files_only=True, use_safetensors=True,
    ).to(device).eval()
    return torch, processor, model, device


def _recognize(crops: list[Image.Image], checkpoint: Path, requested_device: str) -> list[str]:
    try:
        with _inference_lock:
            torch, processor, model, device = _load_checkpoint(checkpoint, requested_device)
            result = []
            with torch.inference_mode():
                for start in range(0, len(crops), _BATCH_SIZE):
                    images = crops[start:start + _BATCH_SIZE]
                    pixels = processor(images=images, return_tensors="pt").pixel_values.to(device)
                    tokens = model.generate(pixels, max_new_tokens=64, num_beams=1, do_sample=False)
                    result.extend(processor.batch_decode(tokens, skip_special_tokens=True))
            return result
    except AppError:
        raise
    except Exception as error:
        _logger.exception("TrOCR could not transcribe a page.")
        raise AppError(status_code=503, detail="TrOCR failed. Check the checkpoint, device, and backend log.") from error


def transcribe_image(
    image: Image.Image, checkpoint: Path, requested_device: str, *, single_crop: bool = False,
) -> tuple[str, None, list[str]]:
    if single_crop:
        warnings = ["Automatic OCR selected TrOCR for this likely handwritten crop. Verify words and numbers against the source."]
        lines = [[ImageOps.exif_transpose(image).convert("RGB")]]
    else:
        warnings = ["TrOCR is experimental for full pages. Verify words, numbers and reading order against the source."]
        lines = _word_crops(image)
    if not lines:
        return "", None, [*warnings, "TrOCR found no readable word regions."]
    predictions = _recognize([word for line in lines for word in line], checkpoint, requested_device)
    if not any(word.strip() for word in predictions):
        return "", None, [*warnings, "TrOCR produced no readable text."]
    if any(not word.strip() for word in predictions):
        warnings.append("TrOCR left some detected regions unreadable.")
    words = iter(word.strip() or "[unreadable]" for word in predictions)
    text = "\n".join(" ".join(next(words) for _ in line) for line in lines)
    return text, None, warnings
