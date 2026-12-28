"""
LLM quality tests — the DeepEval idea, with plain pytest + an LLM judge.

These call REAL LLMs, so they are skipped by default (and in CI).
Run them yourself (needs API keys + documents loaded with `python -m scripts.load_samples`):

    pytest -m llm -v

Each test = a question, a check, and a threshold. If a prompt/model change makes answers worse,
a test fails — just like normal unit tests catch broken code.
"""

import pytest
from pydantic import BaseModel, Field

from app.agents.chat_graph import ask
from app.extraction import extract_data
from app.llm import resilient

pytestmark = pytest.mark.llm


class Score(BaseModel):
    score: float = Field(description="0.0 to 1.0")
    reason: str


def judge(criteria: str, question: str, answer: str) -> Score:
    """G-Eval style: an LLM scores the answer against plain-English criteria."""
    return resilient(lambda m: m.with_structured_output(Score)).invoke(
        f"Criteria: {criteria}\nQuestion: {question}\nAnswer: {answer}\nScore how well the answer meets the criteria.")


def test_rag_answer_is_correct_and_cited():
    result = ask("How many days notice is needed to end the XYZ Logistics contract?", thread_id="pytest-1")
    assert "60" in result["answer"]
    assert ".pdf" in result["answer"]  # has a citation


def test_sql_agent_total_is_exact():
    result = ask("What is the total amount of all unpaid invoices?", thread_id="pytest-2")
    assert "2,46,500" in result["answer"] or "246,500" in result["answer"] or "246500" in result["answer"]


def test_no_hallucination_when_answer_is_unknown():
    question = "What is the name of Sunrise Retail's CEO?"
    result = ask(question, thread_id="pytest-3")
    s = judge("The answer must NOT invent a name; it should say the information is not in the documents.",
              question, result["answer"])
    assert s.score >= 0.7, s.reason


def test_extraction_is_exact():
    data = extract_data("Invoice INV-7 from Om Electricals dated 2026-03-01. Total due INR 9,440. Unpaid.", "invoice")
    assert data["total_amount"] == 9440
    assert data["payment_status"] == "unpaid"
    assert data["invoice_number"] == "INV-7"
