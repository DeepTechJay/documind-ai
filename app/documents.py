"""
documents.py — turn a file (PDF, image, text) into text the AI can read.

Simple idea:
    - Digital PDF  -> the text is already inside, we just pull it out   (PyPDFLoader)
    - Image / scan -> the text is only PIXELS, so we must "read" it     (OCR)
    - .txt         -> just read it

We return LangChain `Document` objects:
    Document(page_content="the text...", metadata={"source": "invoice.pdf", "page": 1})
The metadata travels with the text all the way to the final answer,
so DocuMind can say WHERE an answer came from (citations).
"""

from functools import lru_cache
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}
SUPPORTED_TYPES = {".pdf", ".txt"} | IMAGE_TYPES


@lru_cache
def get_ocr_engine():
    """
    OCR = Optical Character Recognition = reading text from a picture.
    RapidOCR is free, runs on your computer, and installs with pip (no extra software).
    @lru_cache = create it once and reuse it (loading the OCR model is slow).
    """
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def ocr_image(path: Path) -> str:
    """Read the text in an image, top to bottom."""
    result, _ = get_ocr_engine()(str(path))
    # result = list of [box_position, text, confidence] for each line found
    return "\n".join(line[1] for line in (result or []))


def load_document(path: str | Path, source_name: str | None = None) -> list[Document]:
    """Load any supported file and return one Document per page.
    source_name = the name shown in citations (defaults to the file's own name)."""
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        pages = PyPDFLoader(str(path)).load()
        # If a PDF has (almost) no text, it's probably a scan saved as PDF -> not supported here.
        if sum(len(p.page_content.strip()) for p in pages) < 20:
            raise ValueError("This PDF has no readable text (it may be a scan). Upload it as an image instead.")
    elif suffix in IMAGE_TYPES:
        pages = [Document(page_content=ocr_image(path), metadata={"page": 0})]
    elif suffix == ".txt":
        # errors="replace": a file saved in another encoding still loads (odd characters become �)
        pages = [Document(page_content=path.read_text(encoding="utf-8", errors="replace"), metadata={"page": 0})]
    else:
        raise ValueError(f"Unsupported file type '{suffix}'. Use: {', '.join(sorted(SUPPORTED_TYPES))}")

    # Clean metadata: keep only what we need, and use page numbers starting from 1 (human style)
    for p in pages:
        p.metadata = {"source": source_name or path.name, "page": p.metadata.get("page", 0) + 1}
    return pages


def full_text(pages: list[Document]) -> str:
    """Join all pages into one text."""
    return "\n\n".join(p.page_content for p in pages)
