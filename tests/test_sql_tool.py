"""The SQL agent must only READ data, never change it."""

import pytest

from app.agents.tools import run_sql_query
from app.database import init_db

init_db()


@pytest.mark.parametrize("bad_query", [
    "DELETE FROM invoices",
    "DROP TABLE invoices",
    "UPDATE invoices SET total_amount = 0",
    "SELECT * FROM invoices; DROP TABLE invoices",
    "INSERT INTO invoices VALUES (1)",
])
def test_dangerous_sql_is_refused(bad_query):
    assert run_sql_query.invoke({"query": bad_query}).startswith("Error")


def test_select_is_allowed():
    result = run_sql_query.invoke({"query": "SELECT COUNT(*) AS n FROM invoices"})
    assert "n" in result and "0" in result


def test_sql_errors_are_explained_not_crashing():
    result = run_sql_query.invoke({"query": "SELECT * FROM no_such_table"})
    assert result.startswith("SQL error")


def test_rollback_layer_undoes_writes_even_if_the_word_check_is_bypassed(monkeypatch):
    """Defence in depth: switch OFF layer 1 (the word check) and prove layer 2 (rollback) still protects us."""
    from app.agents import tools

    monkeypatch.setattr(tools, "FORBIDDEN_SQL", r"(?!x)x")  # a rule that never matches anything
    tools.run_sql_query.invoke({"query": "WITH t AS (SELECT 1) INSERT INTO documents (filename, status, created_at) "
                                         "SELECT 'hacked.pdf', 'ready', '2026-01-01' FROM t"})
    result = run_sql_query.invoke({"query": "SELECT COUNT(*) AS n FROM documents WHERE filename = 'hacked.pdf'"})
    assert result.splitlines()[1].strip() == "0"


def test_app_can_still_write_after_the_sql_agent_ran():
    """The read-only switch must be turned off again, so the app itself can keep saving documents."""
    from app.database import Document, SessionLocal

    run_sql_query.invoke({"query": "SELECT 1"})
    with SessionLocal() as db:
        db.add(Document(filename="after_sql.txt", status="ready"))
        db.commit()
        assert db.query(Document).filter(Document.filename == "after_sql.txt").count() == 1
