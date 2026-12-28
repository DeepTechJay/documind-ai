"""
STEP 1 — Document loading: PDFs and scanned images -> text.

Run:   python -m learning.lessons.phase4_rag.step1_load_documents

Simple idea:
    - A digital PDF already contains text -> we just pull it out (PyPDFLoader).
    - A scan / photo is only PIXELS -> we must READ it with OCR (Optical Character Recognition).
    Both give us LangChain `Document` objects: text + metadata (where it came from).
"""

from app.config import DATA_DIR
from app.documents import load_document

samples = DATA_DIR / "samples"

# --- 1. A digital PDF ---
pages = load_document(samples / "contract_xyz_logistics.pdf")
print("=== 1. PDF ===")
print("Number of pages:", len(pages))
print("Type of each page:", type(pages[0]).__name__)
print("Metadata:", pages[0].metadata)   # {'source': ..., 'page': 1}  <- used later for citations
print("Text (first 300 chars):\n", pages[0].page_content[:300])

# --- 2. A scanned image (OCR) ---
print("\n=== 2. Scanned image -> OCR ===")
pages = load_document(samples / "scanned_invoice_greenleaf.png")
print("Metadata:", pages[0].metadata)
print("Text read by OCR:\n", pages[0].page_content)

# 👉 Notice OCR's small mistakes (e.g. missing spaces like "22FCRoad").
#    Real scans are messier. That's why the LLM extraction step (Phase 2) is useful:
#    it understands the messy text and still fills the form correctly.
#    In production you might use stronger OCR (Azure Document Intelligence, AWS Textract,
#    or vision LLMs) — the rest of the pipeline stays the same.
