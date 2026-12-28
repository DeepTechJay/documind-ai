"""
services.py — the app's main actions, in one place.

The web API, the scripts and the MCP server all call THESE functions,
so the logic is written once (not copied 3 times).
"""

import uuid
from pathlib import Path

from app.agents.ingest_graph import clear_ingestion, resume_ingestion, run_ingestion
from app.config import UPLOAD_DIR
from app.database import Contract, Document, Invoice, SessionLocal
from app.documents import SUPPORTED_TYPES
from app.vectorstore import delete_document as delete_vectors


def upload_document(filename: str, content: bytes) -> dict:
    """Save an uploaded file, create its database row, and run Workflow 1 on it."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_TYPES:
        raise ValueError(f"Unsupported file type '{suffix}'. Use: {', '.join(sorted(SUPPORTED_TYPES))}")

    # Save with a unique name so two files called "invoice.pdf" don't overwrite each other.
    path = UPLOAD_DIR / f"{uuid.uuid4().hex[:8]}_{Path(filename).name}"
    path.write_bytes(content)

    with SessionLocal() as db:
        doc = Document(filename=Path(filename).name, status="processing")
        db.add(doc)
        db.commit()
        doc_id = doc.id

    result = run_ingestion(doc_id, str(path), Path(filename).name)
    return {"document_id": doc_id, "filename": Path(filename).name, **result}


def review_document(document_id: int, approved: bool) -> dict:
    """A human approves or rejects a paused document."""
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
    if not doc:
        raise LookupError(f"No document with id {document_id}")
    if doc.status != "pending_approval":
        raise ValueError(f"Document {document_id} is not waiting for approval (status: {doc.status})")
    return {"document_id": document_id, **resume_ingestion(document_id, approved)}


def delete_document(document_id: int) -> None:
    """Remove a document everywhere: database rows (invoices/contracts too) and vectors."""
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
        if not doc:
            raise LookupError(f"No document with id {document_id}")
        db.query(Invoice).filter(Invoice.document_id == document_id).delete()
        db.query(Contract).filter(Contract.document_id == document_id).delete()
        db.delete(doc)
        db.commit()
    delete_vectors(document_id)
    clear_ingestion(document_id)
