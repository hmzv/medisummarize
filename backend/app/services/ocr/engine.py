"""OCR helpers. Uncertain output stays uncertain; no medication/date autocorrect."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

from app.core.config import REPO_ROOT, get_settings
from app.core.errors import AppError

_PRINTED_CROP_CONFIDENCE = 65


@dataclass(frozen=True)
class OcrResult:
    text: str
    method: str
    confidence: float | None
    warnings: list[str]


def preprocess_for_ocr(image: Image.Image) -> Image.Image:
    """Limited preprocessing: grayscale, contrast stretch, light denoise."""
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray)
    return gray.filter(ImageFilter.MedianFilter(size=3))


def ocr_image(image: Image.Image) -> OcrResult:
    settings = get_settings()
    checkpoint = settings.trocr_checkpoint_dir
    device = settings.trocr_device
    if settings.ocr_provider == "trocr":
        return _trocr(image, checkpoint, device)
    if settings.ocr_provider == "auto":
        return _automatic_ocr(image, checkpoint, device)
    return _tesseract(image)


def _automatic_ocr(image: Image.Image, checkpoint: Path | None, device: str) -> OcrResult:
    from app.services.ocr.trocr import single_word_line

    line = single_word_line(image)
    if line is None:
        return _tesseract(image)

    printed = _tesseract(ImageOps.exif_transpose(image), single_line=True)
    if (printed.confidence or 0) >= _PRINTED_CROP_CONFIDENCE:
        return printed

    # A tighter border can help Tesseract distinguish small printed characters.
    tight = _tesseract(line, single_line=True)
    if (tight.confidence or 0) >= _PRINTED_CROP_CONFIDENCE:
        return tight
    if not printed.text or (tight.confidence or 0) > (printed.confidence or 0):
        printed = tight

    try:
        handwritten = _trocr(image, checkpoint, device, single_crop=True)
    except AppError as error:
        if error.status_code != 503:
            raise
        printed.warnings.append(f"Automatic OCR kept the Tesseract result because TrOCR was unavailable. {error.detail}")
        return printed
    if handwritten.text:
        return handwritten
    printed.warnings.append("Automatic OCR kept the Tesseract result because TrOCR produced no readable text.")
    return printed


def _trocr(image: Image.Image, checkpoint: Path | None, device: str, *, single_crop: bool = False) -> OcrResult:
    from app.services.ocr.trocr import transcribe_image

    if checkpoint is None:
        raise AppError(status_code=503, detail="Set TROCR_CHECKPOINT_DIR to the trained TrOCR checkpoint folder.")
    text, confidence, warnings = transcribe_image(
        image, (REPO_ROOT / checkpoint).resolve(), device, single_crop=single_crop,
    )
    return OcrResult(text, "trocr", confidence, warnings)


def _tesseract(image: Image.Image, *, single_line: bool = False) -> OcrResult:
    try:
        import pytesseract
    except ImportError as exc:
        raise AppError(status_code=500, detail="OCR is not available on this server.") from exc

    prepared = preprocess_for_ocr(image)
    warnings = ["Tesseract OCR output may contain recognition errors."]
    try:
        if single_line:
            data = pytesseract.image_to_data(prepared, config="--psm 7", output_type=pytesseract.Output.DICT)
            words = [(word.strip(), float(score)) for word, score in zip(data["text"], data["conf"]) if word.strip()]
            text = " ".join(word for word, _ in words)
            confidence = sum(score for _, score in words) / len(words) if words else None
        else:
            text = pytesseract.image_to_string(prepared)
            confidence = _mean_confidence(prepared)
    except pytesseract.TesseractNotFoundError as exc:
        raise AppError(
            status_code=500,
            detail="Tesseract OCR is not installed or not on PATH.",
        ) from exc
    except Exception:
        raise AppError(status_code=400, detail="OCR failed for this image.") from None
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    if not cleaned.strip():
        warnings.append("OCR produced no readable text.")
        return OcrResult("", "ocr", None, warnings)
    if confidence is not None and confidence < 60:
        warnings.append("OCR confidence is low; verify numbers, dates, and medication names.")
    return OcrResult(cleaned, "ocr", confidence, warnings)


def ocr_png_bytes(png_bytes: bytes) -> OcrResult:
    with Image.open(BytesIO(png_bytes)) as image:
        rgb = image.convert("RGB")
        return ocr_image(rgb)


def _mean_confidence(image: Image.Image) -> float | None:
    try:
        import pytesseract

        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        confidences = [int(value) for value in data.get("conf", []) if str(value).lstrip("-").isdigit() and int(value) >= 0]
        if not confidences:
            return None
        return sum(confidences) / len(confidences)
    except Exception:
        return None
