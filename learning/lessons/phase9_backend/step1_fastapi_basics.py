"""
STEP 1 — FastAPI basics: build a tiny API in 40 lines.

Run:   python -m learning.lessons.phase9_backend.step1_fastapi_basics
Then open http://localhost:8001/docs and click "Try it out" on each endpoint. Ctrl+C to stop.

Simple idea:
    An API is a WAITER between programs:
        the client (browser, mobile app, our Streamlit UI) sends a REQUEST
        -> the API does the work -> sends back a RESPONSE (usually JSON).

    REST uses HTTP methods as verbs:
        GET = read    POST = create    PUT/PATCH = update    DELETE = remove
    And status codes as results:
        200 OK   201 Created   400 Bad request   401 Not logged in   404 Not found   422 Invalid data   500 Server error
"""

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Tiny Invoice API")

invoices = {1: {"vendor": "ABC Traders", "amount": 53100.0}}  # a fake "database" (a dict)


class NewInvoice(BaseModel):
    """Pydantic checks incoming data automatically: wrong types -> 422 error, no code needed."""
    vendor: str = Field(min_length=2)
    amount: float = Field(gt=0)  # must be greater than 0


@app.get("/invoices")                      # GET /invoices?min_amount=10000  (query parameter)
def list_invoices(min_amount: float = 0):
    return [{"id": i, **inv} for i, inv in invoices.items() if inv["amount"] >= min_amount]


@app.get("/invoices/{invoice_id}")         # GET /invoices/1  (path parameter)
def get_invoice(invoice_id: int):
    if invoice_id not in invoices:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoices[invoice_id]


@app.post("/invoices", status_code=201)    # POST with a JSON body
def create_invoice(body: NewInvoice):
    new_id = max(invoices) + 1
    invoices[new_id] = body.model_dump()
    return {"id": new_id, **invoices[new_id]}


@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int):
    invoices.pop(invoice_id, None)
    return {"deleted": invoice_id}


if __name__ == "__main__":
    print("Open http://localhost:8001/docs  (Ctrl+C to stop)")
    uvicorn.run(app, port=8001)

# 👉 Try in /docs: POST an invoice with amount -5 -> you get a 422 error explaining why.
#    That validation came free from the Pydantic model. DocuMind's real API: app/api/main.py
