"""
database.py — the app's database (PostgreSQL, or SQLite as a simple fallback).

Simple idea:
    A database = a set of Excel-like tables that many programs can read and write safely.
    SQLAlchemy = a Python library so we can work with tables as Python classes,
                 instead of writing raw SQL for everything (this is called an ORM).

Our 3 tables:
    documents  -> one row per uploaded file (name, type, status, full text, extracted JSON)
    invoices   -> one row per invoice, with clean columns (amount, vendor, due date...)
    contracts  -> one row per contract (parties, dates, notice period...)

The SQL agent (Phase 8) answers questions like "total unpaid invoices?" from these tables.
"""

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.config import settings

# The "engine" = the connection to the database. The URL decides which database:
#   postgresql+psycopg://user:password@host:5432/dbname   -> PostgreSQL
#   sqlite:///path/to/file.db                             -> SQLite (just a file)
engine = create_engine(settings.database_url, pool_pre_ping=True)

# A "session" = one conversation with the database. Use it like:
#     with SessionLocal() as db:
#         db.add(...); db.commit()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """All table classes inherit from this."""


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    doc_type: Mapped[str | None] = mapped_column(String(20))       # invoice / contract / resume / policy
    classified_by: Mapped[str | None] = mapped_column(String(20))  # "ml-model" or "llm"
    status: Mapped[str] = mapped_column(String(30), default="processing")
    # status values: processing -> pending_approval -> ready   (or rejected / failed)
    text: Mapped[str | None] = mapped_column(Text)                 # full text of the document
    extracted_data: Mapped[dict | None] = mapped_column(JSON)      # what the LLM extracted
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    invoice_number: Mapped[str] = mapped_column(String(100))
    vendor_name: Mapped[str] = mapped_column(String(255))
    invoice_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date)
    total_amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10), default="INR")
    payment_status: Mapped[str] = mapped_column(String(20))  # paid / unpaid / unknown


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255))
    parties: Mapped[str] = mapped_column(Text)  # names joined with " | "
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    monthly_fee: Mapped[float | None] = mapped_column(Float)
    termination_notice_days: Mapped[int | None] = mapped_column(Integer)
    governing_law: Mapped[str | None] = mapped_column(String(255))


def init_db() -> None:
    """Create all tables (only the ones that don't exist yet)."""
    Base.metadata.create_all(engine)


def parse_date(value: str | None) -> date | None:
    """Turn '2026-01-05' into a real date. Returns None if empty or invalid."""
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None
