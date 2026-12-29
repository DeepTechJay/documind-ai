"""
common.py — small helpers shared by the lesson scripts (so each lesson stays short).
"""

from pathlib import Path

from langchain_core.documents import Document

from app.config import DATA_DIR
from app.documents import SUPPORTED_TYPES, load_document
from app.vectorstore import splitter

SAMPLES = DATA_DIR / "samples"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"  # learning/outputs/: charts (not in Git)
OUTPUT_DIR.mkdir(exist_ok=True)


def sample_pages() -> list[Document]:
    """Load all 9 sample documents. The type comes from the file name (invoice_..., contract_...)."""
    pages = []
    for path in sorted(SAMPLES.iterdir()):
        if path.suffix.lower() not in SUPPORTED_TYPES:  # skip hidden files like macOS's .DS_Store
            continue
        doc_type = path.stem.split("_")[0].replace("scanned", "invoice")
        for page in load_document(path):
            page.metadata["doc_type"] = doc_type
            pages.append(page)
    return pages


def load_eval_dataset() -> list[dict]:
    """Questions with known correct answers (data/eval/qa_dataset.json), used in Phase 10."""
    import json

    return json.loads((DATA_DIR / "eval" / "qa_dataset.json").read_text(encoding="utf-8"))


def answer_with_rag(question: str) -> tuple[str, list[str]]:
    """Answer using DocuMind's real retrieval (hybrid + rerank) and return (answer, contexts).
    Needs documents loaded:  python -m scripts.load_samples"""
    from app.llm import resilient
    from app.retrieval import format_chunks, retrieve

    chunks = retrieve(question)
    prompt = (f"Answer ONLY from the context. If it's not there, say you don't know.\n\n"
              f"<context>\n{format_chunks(chunks)}\n</context>\n\nQuestion: {question}")
    return resilient().invoke(prompt).text, [c.page_content for c in chunks]  # main model + backups


def sample_chunks() -> list[Document]:
    """The sample documents, cut into chunks (same settings as the real app)."""
    chunks = splitter.split_documents(sample_pages())
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk"] = i
        chunk.metadata["document_id"] = chunk.metadata["source"]
    return chunks
