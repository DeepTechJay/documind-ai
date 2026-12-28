"""
STEP 2 — Databases with SQLAlchemy: tables as Python classes (ORM) + raw SQL.

Run:   python -m learning.lessons.phase9_backend.step2_sqlalchemy_basics

Simple idea:
    SQL database = tables with rows and columns (PostgreSQL, MySQL, SQLite...).
    ORM (Object-Relational Mapper) = work with rows as Python objects instead of writing SQL strings.
        Invoice(vendor="ABC", amount=53100)   <->   INSERT INTO invoices ...

    CRUD = Create, Read, Update, Delete — the 4 basic operations of every app.
    We use an in-memory SQLite database here (nothing to install). Same code works on PostgreSQL:
    only the URL changes (see DATABASE_URL in .env).
"""

from sqlalchemy import Float, String, create_engine, func, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///:memory:")  # PostgreSQL: "postgresql+psycopg://user:pass@host/db"


class Base(DeclarativeBase):
    pass


class Invoice(Base):                      # a class = a table
    __tablename__ = "invoices"
    id: Mapped[int] = mapped_column(primary_key=True)
    vendor: Mapped[str] = mapped_column(String(100))
    amount: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(10))


Base.metadata.create_all(engine)          # CREATE TABLE ...

with Session(engine) as db:               # a session = one conversation with the database
    # CREATE
    db.add_all([
        Invoice(vendor="ABC Traders", amount=53100, status="unpaid"),
        Invoice(vendor="XYZ Logistics", amount=185000, status="unpaid"),
        Invoice(vendor="CloudNet", amount=12500, status="paid"),
    ])
    db.commit()                           # save for real (a "transaction")

    # READ (with a filter)
    unpaid = db.scalars(select(Invoice).where(Invoice.status == "unpaid")).all()
    print("Unpaid:", [(i.vendor, i.amount) for i in unpaid])

    # AGGREGATE (SUM / COUNT / GROUP BY)
    rows = db.execute(select(Invoice.status, func.count(), func.sum(Invoice.amount)).group_by(Invoice.status)).all()
    print("By status:", rows)

    # UPDATE
    abc = db.scalars(select(Invoice).where(Invoice.vendor == "ABC Traders")).one()
    abc.status = "paid"
    db.commit()

    # DELETE
    db.delete(db.get(Invoice, 3))
    db.commit()

    # RAW SQL — exactly what DocuMind's SQL agent writes and runs
    result = db.execute(text("SELECT vendor, amount FROM invoices WHERE status = 'unpaid' ORDER BY amount DESC"))
    print("Raw SQL:", result.all())

# 👉 Interview: "I used SQLAlchemy 2.0 ORM for the app's tables and a read-only raw-SQL tool for the
#    agent. The same code runs on SQLite locally and PostgreSQL in Docker — only DATABASE_URL changes."
