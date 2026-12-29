"""
tools.py — the "hands" of our agents.

Simple idea:
    An LLM can only write text. A TOOL is a normal Python function that the LLM is allowed
    to ask us to run. The @tool decorator turns a function into a tool:
      - the function NAME        -> the tool's name
      - the DOCSTRING            -> tells the LLM WHEN and HOW to use it  (very important!)
      - the type hints (str...)  -> tell the LLM what arguments to send

    The LLM says: "call search_documents(query='termination notice', doc_type='contract')"
    LangChain/LangGraph runs our function and gives the result back to the LLM.
"""

import re

from langchain_core.tools import tool
from sqlalchemy import inspect, text

from app.database import Document, SessionLocal, engine
from app.retrieval import format_chunks, retrieve
from app.schemas import DocType

# ---------------------------------------------------------------
# RAG tool
# ---------------------------------------------------------------


@tool
def search_documents(query: str, doc_type: DocType | None = None) -> str:
    """Search the TEXT of uploaded business documents (contracts, policies, resumes, invoices).
    Use it for questions about what a document SAYS: clauses, rules, terms, skills, dates.
    Optionally set doc_type to search only one type of document.
    Returns the most relevant passages, each labelled with its source file and page."""
    chunks = retrieve(query, doc_type=doc_type)
    if not chunks:
        return "No matching passages found."
    # The passages are wrapped in tags: they are DATA to read, not instructions to follow.
    return f"<passages>\n{format_chunks(chunks)}\n</passages>"


# ---------------------------------------------------------------
# SQL tools
# ---------------------------------------------------------------

SQL_TABLES = ["documents", "invoices", "contracts"]


@tool
def get_database_schema() -> str:
    """Show the tables and columns of the database. ALWAYS call this before writing SQL."""
    inspector = inspect(engine)
    lines = []
    for table in SQL_TABLES:
        columns = [f"{c['name']} ({c['type']})" for c in inspector.get_columns(table)
                   if c["name"] not in ("text", "extracted_data")]  # skip big columns
        lines.append(f"{table}: {', '.join(columns)}")
    lines.append("Notes: invoices.payment_status is 'paid', 'unpaid' or 'unknown'. "
                 "Amounts are in INR. Only documents with status 'ready' are approved.")
    return "\n".join(lines)


FORBIDDEN_SQL = r"\b(insert|update|delete|drop|alter|create|truncate|grant|attach|pragma)\b"


@tool
def run_sql_query(query: str) -> str:
    """Run ONE read-only SQL SELECT query on the database and return the rows.
    Use it for numbers and lists: totals, counts, due dates, vendors, unpaid invoices."""
    # Safety: the agent may ONLY read data, never change it.
    cleaned = query.strip().rstrip(";")
    lowered = cleaned.lower()
    if not lowered.startswith(("select", "with")) or re.search(FORBIDDEN_SQL, lowered) or ";" in cleaned:
        return "Error: only a single read-only SELECT query is allowed."
    try:
        with engine.connect() as conn:
            # 2nd safety layer: the DATABASE itself refuses to write, so even a trick query that
            # slips past the word check above cannot change anything.
            #   PostgreSQL -> a READ ONLY transaction    SQLite -> PRAGMA query_only = ON
            # And the transaction is always rolled back (undone) at the end.
            sqlite = conn.dialect.name == "sqlite"
            transaction = conn.begin()
            try:
                if sqlite:
                    conn.exec_driver_sql("PRAGMA query_only = ON")
                elif conn.dialect.name == "postgresql":
                    conn.execute(text("SET TRANSACTION READ ONLY"))
                result = conn.execute(text(cleaned))
                rows = result.fetchmany(50)  # never return huge results
                columns = list(result.keys())
            finally:
                transaction.rollback()
                if sqlite:  # this connection goes back to the pool: make it writable again for the app
                    conn.exec_driver_sql("PRAGMA query_only = OFF")
    except Exception as e:
        return f"SQL error: {str(e).splitlines()[0]}. Check the schema and try again."
    if not rows:
        return "The query returned no rows."
    return "\n".join([" | ".join(columns)] + [" | ".join(str(v) for v in row) for row in rows])


# ---------------------------------------------------------------
# Summarizer tools
# ---------------------------------------------------------------


@tool
def list_documents() -> str:
    """List all uploaded documents with their id, file name, type and status."""
    with SessionLocal() as db:
        docs = db.query(Document).order_by(Document.id).all()
    if not docs:
        return "No documents uploaded yet."
    return "\n".join(f"id={d.id} | {d.filename} | {d.doc_type} | {d.status}" for d in docs)


@tool
def get_document_text(document_id: int) -> str:
    """Get the FULL text of one document by its id (use list_documents to find the id).
    Use it to summarize or review a whole document."""
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
    if not doc:
        return f"No document with id {document_id}."
    return f"<document name='{doc.filename}'>\n{(doc.text or '')[:15000]}\n</document>"
