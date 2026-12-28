"""
schemas.py — the "forms" we ask the LLM to fill in.

Simple idea:
    Instead of asking the LLM "tell me about this invoice" (free text),
    we give it a FORM with exact boxes: invoice_number, vendor_name, total_amount...
    LangChain's .with_structured_output(InvoiceData) makes the LLM fill exactly these boxes,
    and we get back a real Python object we can save to the database.

The `description=` text is IMPORTANT: the LLM reads it to know what goes in each box.
`str | None` = the box may stay empty. Real documents often miss details, and an empty
box is much better than the LLM inventing a value (or the whole upload failing).
"""

from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal["invoice", "contract", "resume", "policy"]
DOC_TYPES: list[str] = ["invoice", "contract", "resume", "policy"]


class InvoiceData(BaseModel):
    """Key details from an invoice (a bill)."""

    invoice_number: str | None = Field(description="The invoice number / reference, e.g. INV-2026-001")
    vendor_name: str | None = Field(description="The company that SENT the invoice (the seller)")
    invoice_date: str | None = Field(description="Invoice date in YYYY-MM-DD format")
    due_date: str | None = Field(description="Payment due date in YYYY-MM-DD format")
    total_amount: float | None = Field(
        description="FINAL total amount due including tax, as a plain number, e.g. 53100")
    currency: str = Field(default="INR", description="Currency code, e.g. INR")
    payment_status: Literal["paid", "unpaid", "unknown"] = Field(default="unknown", description="Is the invoice paid?")


class ContractData(BaseModel):
    """Key details from a contract / agreement."""

    title: str | None = Field(description="Type of agreement, e.g. 'Service Agreement'")
    parties: list[str] | None = Field(description="Names of the companies or people who signed it")
    start_date: str | None = Field(description="Start date in YYYY-MM-DD format")
    end_date: str | None = Field(description="End date in YYYY-MM-DD format, if mentioned")
    monthly_fee: float | None = Field(description="Monthly fee as a plain number, if mentioned")
    termination_notice_days: int | None = Field(description="Days of notice needed to end the contract")
    governing_law: str | None = Field(description="Which country's / city's law and courts apply")


class ResumeData(BaseModel):
    """Key details from a resume / CV."""

    candidate_name: str | None = Field(description="Full name of the candidate")
    email: str | None = Field(description="Email address")
    current_role: str | None = Field(description="Current or most recent job title")
    years_of_experience: float | None = Field(description="Total years of work experience")
    skills: list[str] | None = Field(description="List of skills")


class PolicyData(BaseModel):
    """Key details from a company policy."""

    policy_name: str | None = Field(description="Name of the policy, e.g. 'Employee Leave Policy'")
    effective_date: str | None = Field(description="Date the policy starts, in YYYY-MM-DD format")
    key_rules: list[str] | None = Field(description="The 3-6 most important rules, each as one short sentence")


# Which form to use for which document type
EXTRACTION_SCHEMAS: dict[str, type[BaseModel]] = {
    "invoice": InvoiceData,
    "contract": ContractData,
    "resume": ResumeData,
    "policy": PolicyData,
}
