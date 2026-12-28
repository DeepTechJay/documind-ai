"""
STEP 3 — Structured output: make the LLM fill a FORM, not write an essay.

Run:   python -m learning.lessons.phase2_langchain_core.step3_structured_output

Simple idea:
    Phase 1 showed: asking nicely ("reply with only the type") USUALLY works.
    Structured output GUARANTEES the shape: we pass a Pydantic class (the form),
    and get back a real Python object with exactly those fields and types.

    This is the core of DocuMind's Extraction step (app/extraction.py).
"""

from pydantic import BaseModel, Field

from app.config import DATA_DIR
from app.documents import full_text, load_document
from app.llm import get_llm
from app.schemas import InvoiceData

llm = get_llm()

# ---------------------------------------------------------------
# Part A: a tiny form
# ---------------------------------------------------------------


class Sentiment(BaseModel):
    """How does the customer feel?"""

    mood: str = Field(description="One of: happy, neutral, angry")
    reason: str = Field(description="One short sentence explaining why")


feedback = "I've emailed 3 times about invoice INV-221 and nobody replies. Very poor service."
result = llm.with_structured_output(Sentiment).invoke(feedback)

print("=== Part A ===")
print("Type of result:", type(result).__name__)   # Sentiment  (a real Python object!)
print("mood   =", result.mood)
print("reason =", result.reason)

# ---------------------------------------------------------------
# Part B: the REAL DocuMind invoice form, on a real sample invoice
# ---------------------------------------------------------------
text = full_text(load_document(DATA_DIR / "samples" / "invoice_xyz_logistics.pdf"))
print("\n=== Part B: the invoice text (first 300 chars) ===")
print(text[:300], "...")

invoice = llm.with_structured_output(InvoiceData).invoke(f"Extract the invoice details:\n{text}")
print("\n=== Extracted (InvoiceData object) ===")
for field, value in invoice.model_dump().items():
    print(f"  {field:15} = {value!r}")

# Because it's a real object, code can USE it directly:
if invoice.total_amount and invoice.total_amount > 100_000:
    print(f"\n⚠️  Big invoice ({invoice.total_amount:,.0f}) -> DocuMind will ask a human to approve it!")

# 👉 How it works inside: LangChain turns the Pydantic class into a JSON schema and uses the
#    model's tool-calling / JSON mode, so the model MUST answer in that shape. Pydantic then
#    validates the types (e.g. total_amount must be a number).
