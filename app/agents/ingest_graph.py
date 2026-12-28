"""
ingest_graph.py — WORKFLOW 1: what happens when a document is uploaded.

    START
      │
      ▼
    load ──► classify ──► extract ──► big invoice? ──yes──► human_review ──approved?──no──► reject ──► END
                                          │                (PAUSES here!)       │ yes
                                          │ no                                  │
                                          └──────────────► save ◄───────────────┘
                                                            │
                                                            ▼
                                                          index ──► END

LangGraph ideas used here:
    - State:            IngestState, the shared notebook every step reads and writes
    - Nodes:            plain Python functions (load_node, classify_node...)
    - Edges:            fixed arrows (load -> classify)
    - Conditional edge: a function that picks the next step (needs_approval)
    - interrupt():      PAUSE the graph and wait for a human decision (human-in-the-loop)
    - Checkpointer:     saves the state, so the paused graph can resume later
"""

from functools import lru_cache
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.classifier import classify_document
from app.config import settings
from app.database import Contract, Document, Invoice, SessionLocal, parse_date
from app.documents import full_text, load_document
from app.extraction import extract_data
from app.vectorstore import index_document

from .memory import get_checkpointer


class IngestState(TypedDict, total=False):
    """The shared notebook. total=False = every field is optional (filled step by step)."""

    document_id: int
    file_path: str
    filename: str  # original name, used in citations
    text: str
    doc_type: str
    confidence: float
    classified_by: str
    extracted: dict
    approved: bool
    status: str


def update_document(document_id: int, **fields) -> None:
    """Small helper: change some columns of a document row."""
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
        for key, value in fields.items():
            setattr(doc, key, value)
        db.commit()


# ---------------------------------------------------------------
# Nodes (each one = one step). They get the state, return ONLY what they changed.
# ---------------------------------------------------------------


def load_node(state: IngestState) -> dict:
    text = full_text(load_document(state["file_path"]))
    update_document(state["document_id"], text=text)
    return {"text": text}


def classify_node(state: IngestState) -> dict:
    result = classify_document(state["text"])  # {"doc_type", "confidence", "classified_by"}
    update_document(state["document_id"], doc_type=result["doc_type"], classified_by=result["classified_by"])
    return result


def extract_node(state: IngestState) -> dict:
    extracted = extract_data(state["text"], state["doc_type"])
    update_document(state["document_id"], extracted_data=extracted)
    return {"extracted": extracted}


def human_review_node(state: IngestState) -> dict:
    update_document(state["document_id"], status="pending_approval")
    # ⏸️ interrupt() STOPS the graph here and sends this info to whoever is running it.
    # The graph waits (state saved by the checkpointer) until someone resumes it with
    # Command(resume={"approved": True/False}). That value is returned by interrupt().
    decision = interrupt({
        "question": f"Invoice above INR {settings.approval_threshold:,.0f}. Approve it?",
        "extracted": state["extracted"],
    })
    return {"approved": bool(decision.get("approved"))}


def save_node(state: IngestState) -> dict:
    """Write the extracted data into the proper database table."""
    data, doc_id = state["extracted"], state["document_id"]
    with SessionLocal() as db:
        # Remove rows from an earlier (failed or repeated) run first, so a document is never
        # counted twice. Doing a step twice gives the same result = "idempotent".
        db.query(Invoice).filter(Invoice.document_id == doc_id).delete()
        db.query(Contract).filter(Contract.document_id == doc_id).delete()
        if state["doc_type"] == "invoice":
            db.add(Invoice(
                document_id=doc_id, invoice_number=data.get("invoice_number") or "UNKNOWN",
                vendor_name=data.get("vendor_name") or "UNKNOWN",
                invoice_date=parse_date(data.get("invoice_date")), due_date=parse_date(data.get("due_date")),
                total_amount=data.get("total_amount") or 0, currency=data.get("currency") or "INR",
                payment_status=data.get("payment_status") or "unknown",
            ))
        elif state["doc_type"] == "contract":
            db.add(Contract(
                document_id=doc_id, title=data.get("title") or "Agreement",
                parties=" | ".join(data.get("parties") or []),
                start_date=parse_date(data.get("start_date")), end_date=parse_date(data.get("end_date")),
                monthly_fee=data.get("monthly_fee"), termination_notice_days=data.get("termination_notice_days"),
                governing_law=data.get("governing_law"),
            ))
        db.commit()  # resumes and policies keep their data in documents.extracted_data
    return {}


def index_node(state: IngestState) -> dict:
    pages = load_document(state["file_path"], source_name=state["filename"])
    index_document(state["document_id"], state["doc_type"], pages)
    update_document(state["document_id"], status="ready")
    return {"status": "ready"}


def reject_node(state: IngestState) -> dict:
    update_document(state["document_id"], status="rejected")
    return {"status": "rejected"}


# ---------------------------------------------------------------
# Conditional edges (decide where to go next)
# ---------------------------------------------------------------


def needs_approval(state: IngestState) -> str:
    amount = state["extracted"].get("total_amount") or 0
    if state["doc_type"] == "invoice" and amount > settings.approval_threshold:
        return "human_review"
    return "save"


def after_review(state: IngestState) -> str:
    return "save" if state["approved"] else "reject"


# ---------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------


@lru_cache
def get_ingest_graph():
    builder = StateGraph(IngestState)

    builder.add_node("load", load_node)
    builder.add_node("classify", classify_node)
    builder.add_node("extract", extract_node)
    builder.add_node("human_review", human_review_node)
    builder.add_node("save", save_node)
    builder.add_node("index", index_node)
    builder.add_node("reject", reject_node)

    builder.add_edge(START, "load")
    builder.add_edge("load", "classify")
    builder.add_edge("classify", "extract")
    builder.add_conditional_edges("extract", needs_approval, ["human_review", "save"])
    builder.add_conditional_edges("human_review", after_review, ["save", "reject"])
    builder.add_edge("save", "index")
    builder.add_edge("index", END)
    builder.add_edge("reject", END)

    return builder.compile(checkpointer=get_checkpointer())


# ---------------------------------------------------------------
# Easy functions for the API / scripts
# ---------------------------------------------------------------


def _config(document_id: int) -> dict:
    # Each document gets its own thread ("save slot") in the checkpointer.
    return {"configurable": {"thread_id": f"ingest-{document_id}"}}


def _result(output: dict) -> dict:
    if "__interrupt__" in output:  # the graph paused for a human
        return {"status": "pending_approval", "review": output["__interrupt__"][0].value}
    return {"status": output.get("status")}


def run_ingestion(document_id: int, file_path: str, filename: str) -> dict:
    """Start processing a new document. Returns its status (ready / pending_approval)."""
    start = {"document_id": document_id, "file_path": file_path, "filename": filename}
    clear_ingestion(document_id)  # start from a clean save-slot
    try:
        output = get_ingest_graph().invoke(start, _config(document_id))
    except Exception as e:
        update_document(document_id, status="failed")
        return {"status": "failed", "error": str(e).splitlines()[0]}
    return _result(output)


def clear_ingestion(document_id: int) -> None:
    """Delete the saved workflow state of a document (e.g. when the document is deleted)."""
    get_checkpointer().delete_thread(_config(document_id)["configurable"]["thread_id"])


def resume_ingestion(document_id: int, approved: bool) -> dict:
    """Continue a paused document with the human's decision."""
    try:
        output = get_ingest_graph().invoke(Command(resume={"approved": approved}), _config(document_id))
    except Exception as e:
        update_document(document_id, status="failed")
        return {"status": "failed", "error": str(e).splitlines()[0]}
    return _result(output)
