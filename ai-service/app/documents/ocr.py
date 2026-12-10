"""Text of scanned documents and photos, through an OCR provider.

Two providers:

- ``tesseract`` — on this machine, inside the container: the image of the
  document never leaves the service. The default.
- ``mistral`` — a hosted API: it sends the image of identity documents to a
  third party, which needs a signed processing agreement (DPA), an EU-hosted
  provider and the AIPD (see docs/rgpd).

With none, images are still checked for quality, and PDFs with a text layer
are still read.
"""

import asyncio
import base64
import io
from typing import List, Optional

import httpx
from loguru import logger

from app.core.config import settings

# Pages of a scanned PDF read at most: proofs and certificates hold their
# identifying text on the first pages, and each page costs ~1-2 s of CPU.
_MAX_PDF_PAGES = 3
# Tesseract reads best around 300 dpi. Scanned pages are rendered at that;
# photos of a card are enlarged further, and read as scattered text (page
# segmentation 11) rather than as a page of paragraphs: measured on real
# photos of a residence permit, 16 words read before, 575 and the MRZ after.
_PDF_SCALE = 300 / 72
_MIN_WIDTH, _MAX_SIDE = 2400, 4000
_PSM = {"page": "--psm 3", "photo": "--psm 11"}


def is_enabled() -> bool:
    if settings.ocr_provider == "tesseract":
        return True
    return settings.ocr_provider == "mistral" and bool(settings.ocr_api_key)


async def extract_text(content: bytes, content_type: str) -> Optional[str]:
    """Plain text of the document, or None when OCR is off or fails."""
    if settings.ocr_provider == "tesseract":
        # CPU-bound: off the event loop.
        return await asyncio.to_thread(_tesseract, content, content_type)
    if not is_enabled():
        return None

    data_url = f"data:{content_type};base64,{base64.b64encode(content).decode()}"
    document = (
        {"type": "document_url", "document_url": data_url}
        if content_type == "application/pdf"
        else {"type": "image_url", "image_url": data_url}
    )
    try:
        async with httpx.AsyncClient(timeout=settings.ocr_timeout_seconds) as client:
            response = await client.post(
                settings.ocr_api_url,
                headers={"Authorization": f"Bearer {settings.ocr_api_key}"},
                json={"model": settings.ocr_model, "document": document},
            )
            response.raise_for_status()
            pages = response.json().get("pages", [])
            return "\n".join(page.get("markdown", "") for page in pages)
    except (httpx.HTTPError, ValueError) as exc:
        # Never log the response body: it holds the document's content.
        logger.warning(f"OCR failed ({type(exc).__name__}); falling back to quality checks only.")
        return None


def _pages(content: bytes, content_type: str) -> List["Image.Image"]:  # noqa: F821
    from PIL import Image, ImageOps

    if content_type == "application/pdf":
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(content)
        try:
            return [
                pdf[i].render(scale=_PDF_SCALE).to_pil()
                for i in range(min(len(pdf), _MAX_PDF_PAGES))
            ]
        finally:
            pdf.close()
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(content)))
    return [image]


def _prepare(image: "Image.Image") -> "Image.Image":  # noqa: F821
    from PIL import Image

    image = image.convert("L")
    width, height = image.size
    if width < _MIN_WIDTH:
        factor = _MIN_WIDTH / width
        image = image.resize((round(width * factor), round(height * factor)), Image.LANCZOS)
    elif max(width, height) > _MAX_SIDE:
        image.thumbnail((_MAX_SIDE, _MAX_SIDE), Image.LANCZOS)
    return image


def _tesseract(content: bytes, content_type: str) -> Optional[str]:
    try:
        import pytesseract

        config = _PSM["page" if content_type == "application/pdf" else "photo"]
        texts = [
            pytesseract.image_to_string(
                _prepare(page), lang=settings.ocr_languages, config=config,
                timeout=settings.ocr_timeout_seconds,
            )
            for page in _pages(content, content_type)
        ]
    except Exception as exc:  # noqa: BLE001 — a broken file or missing binary must not fail the analysis
        logger.warning(f"Local OCR failed ({type(exc).__name__}); falling back to quality checks only.")
        return None
    text = "\n".join(texts).strip()
    return text or None
