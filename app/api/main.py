"""
main.py — the DocuMind REST API (FastAPI).

Run:   uvicorn app.api.main:app --reload
Then open http://localhost:8000/docs  -> an automatic, clickable page to try every endpoint.

Simple idea:
    An API is a "waiter" between programs. The web UI (or any app) sends a request like
    "POST /chat {message: 'total unpaid?'}", and the API brings back the answer as JSON.

Endpoints:
    GET    /health                    is the server alive?                (public)
    POST   /auth/token                log in, get a JWT token             (public)
    POST   /documents                 upload a file -> runs Workflow 1    🔒
    GET    /documents                 list all documents                  🔒
    GET    /documents/{id}            one document + extracted data       🔒
    POST   /documents/{id}/review     approve / reject (human-in-the-loop)🔒
    DELETE /documents/{id}            delete a document                   🔒
    GET    /invoices                  all invoice records                 🔒
    POST   /chat                      ask a question -> runs Workflow 2   🔒
    POST   /route                     which agent WOULD answer? (testing) 🔒
"""

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

from app import services
from app.agents.chat_graph import ask, route_question
from app.api.auth import check_credentials, create_token, get_current_user
from app.config import settings
from app.database import Document, Invoice, SessionLocal, init_db
from app.guardrails import mask_pii

# --- Logging: write down what happens (with private data masked) ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("documind")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts (before 'yield') and once when it stops (after)."""
    init_db()
    if settings.jwt_secret == "change-me-in-production":
        log.warning("JWT_SECRET is the default value. Set a long random JWT_SECRET in .env before going public.")
    log.info("DocuMind API started")
    yield


app = FastAPI(
    title="DocuMind API",
    description="Multi-agent AI assistant for business documents. Log in with the 🔒 Authorize button.",
    version="1.0.0",
    lifespan=lifespan,
)


# --- Middleware: code that runs around EVERY request (here: timing + logging = basic monitoring) ---
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    log.info(f"{request.method} {request.url.path} -> {response.status_code} ({time.time() - start:.2f}s)")
    return response


# --- Error handling: never show ugly crashes to users ---
@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    log.exception("Unexpected error")
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on the server. Check the logs."})


# --- Request / response shapes (Pydantic checks incoming data automatically) ---
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000, examples=["What is the total of unpaid invoices?"])
    thread_id: str | None = Field(default=None, description="Same id = same conversation (memory)")


class ChatResponse(BaseModel):
    answer: str
    agent: str
    thread_id: str


class ReviewRequest(BaseModel):
    approved: bool


# ---------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


@app.post("/auth/token", tags=["auth"])
def login(form: OAuth2PasswordRequestForm = Depends()):
    if not check_credentials(form.username, form.password):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    return {"access_token": create_token(form.username), "token_type": "bearer"}


# ---------------------------------------------------------------
# Protected endpoints (🔒 need a token)
# ---------------------------------------------------------------


@app.post("/documents", tags=["documents"])
def upload(file: UploadFile = File(...), user: str = Depends(get_current_user)):
    content = file.file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB)")
    try:
        return services.upload_document(file.filename or "upload.txt", content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/documents", tags=["documents"])
def list_documents(user: str = Depends(get_current_user)):
    with SessionLocal() as db:
        docs = db.query(Document).order_by(Document.id.desc()).all()
    return [
        {"id": d.id, "filename": d.filename, "doc_type": d.doc_type, "classified_by": d.classified_by,
         "status": d.status, "created_at": d.created_at}
        for d in docs
    ]


@app.get("/documents/{document_id}", tags=["documents"])
def get_document(document_id: int, user: str = Depends(get_current_user)):
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"id": doc.id, "filename": doc.filename, "doc_type": doc.doc_type, "status": doc.status,
            "classified_by": doc.classified_by, "extracted_data": doc.extracted_data, "text": doc.text}


@app.post("/documents/{document_id}/review", tags=["documents"])
def review(document_id: int, body: ReviewRequest, user: str = Depends(get_current_user)):
    try:
        result = services.review_document(document_id, body.approved)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    log.info(f"Document {document_id} {'approved' if body.approved else 'rejected'} by {user}")
    return result


@app.delete("/documents/{document_id}", tags=["documents"])
def delete(document_id: int, user: str = Depends(get_current_user)):
    try:
        services.delete_document(document_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"deleted": document_id}


@app.get("/invoices", tags=["data"])
def list_invoices(user: str = Depends(get_current_user)):
    with SessionLocal() as db:
        rows = db.query(Invoice).order_by(Invoice.due_date).all()
    return [
        {"invoice_number": i.invoice_number, "vendor": i.vendor_name, "invoice_date": i.invoice_date,
         "due_date": i.due_date, "amount": i.total_amount, "currency": i.currency, "status": i.payment_status}
        for i in rows
    ]


@app.post("/chat", response_model=ChatResponse, tags=["chat"])
def chat(body: ChatRequest, user: str = Depends(get_current_user)):
    thread_id = body.thread_id or uuid.uuid4().hex  # new conversation if none given
    log.info(f"[chat {thread_id[:6]}] {user}: {mask_pii(body.message)[:200]}")
    try:
        result = ask(body.message, thread_id=f"{user}:{thread_id}")  # users can't read each other's chats
    except Exception as e:
        # Usually: every free model is rate-limited (429) or busy (503) at the same moment.
        # Answer politely with "503 Service Unavailable" instead of crashing with a 500.
        log.warning(f"[chat {thread_id[:6]}] all models failed: {str(e).splitlines()[0][:150]}")
        raise HTTPException(503, "All free AI models are busy or at their daily limit right now. "
                                 "Please wait a minute and try again.") from e
    return ChatResponse(answer=result["answer"], agent=result["agent"], thread_id=thread_id)


class RouteResponse(BaseModel):
    agent: str   # who would answer: rag_agent / sql_agent / summarizer_agent / general / guardrail
    reason: str  # the supervisor's one-line explanation


@app.post("/route", response_model=RouteResponse, tags=["chat"])
def route(body: ChatRequest, user: str = Depends(get_current_user)):
    """Test the supervisor: which agent WOULD answer this message? (Doesn't run the agent.)"""
    try:
        return RouteResponse(**route_question(body.message))
    except Exception as e:
        raise HTTPException(503, "All free AI models are busy or at their daily limit. Try again soon.") from e
