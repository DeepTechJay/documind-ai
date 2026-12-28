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
