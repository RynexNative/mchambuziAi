"""Tesseract OCR for scanned PDF pages (languages from OCR_LANGUAGES, e.g. eng+swa)."""

from __future__ import annotations

import io

from app.ingestion.extract import OcrFunc


def tesseract_ocr(languages: str, timeout_seconds: int) -> OcrFunc:
    """Return an OcrFunc. Fails early if Tesseract or a language pack is missing."""
    import pytesseract

    installed = set(pytesseract.get_languages(config=""))
    missing = [lang for lang in languages.split("+") if lang not in installed]
    if missing:
        raise RuntimeError(f"Tesseract language data missing: {', '.join(missing)}")

    def run(png: bytes) -> str:
        from PIL import Image

        with Image.open(io.BytesIO(png)) as image:
            return str(pytesseract.image_to_string(image, lang=languages, timeout=timeout_seconds))

    return run
