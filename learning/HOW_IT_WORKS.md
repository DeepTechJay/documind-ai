# 🧭 How DocuMind works, end to end (in simple words)

> Read this once before the lessons. It follows **one document upload** and **one question** through
> every file of the real app. Each part says **what happens**, **which file does it**, and **why**.

---

## 1. The problem, in one paragraph

A company has hundreds of PDFs: invoices (bills), contracts, resumes, policies. People waste hours
answering simple questions like *"How much do we owe in total?"* or *"What is the notice period in the
XYZ contract?"*. DocuMind **reads** every document once, **stores** it in two smart ways, and then lets
anyone **ask in plain English**. A small **team of AI agents** answers, with sources.

**Analogy:** a very fast office assistant who files every paper the moment it arrives (in a
cabinet *and* in a spreadsheet), and later answers questions by looking in the right place.

---

## 2. The big picture

```
   YOU (browser)
     │  http://localhost:8501
     ▼
 ┌──────────────────────┐      HTTP + login token (JWT)      ┌───────────────────────────────┐
 │  Streamlit UI        │ ─────────────────────────────────► │  FastAPI backend              │
 │  ui/app.py           │ ◄───────────────────────────────── │  app/api/main.py              │
 │  (only shows things) │            JSON answers            │  (the "waiter")               │
 └──────────────────────┘                                    └──────┬───────────────┬────────┘
                                                                    │               │
                                         Workflow 1: UPLOAD         │               │   Workflow 2: CHAT
                                         app/agents/ingest_graph.py ▼               ▼   app/agents/chat_graph.py
                                                         ┌──────────────────────────────────────┐
                                                         │  LangGraph workflows + AI agents     │
                                                         └───┬───────────┬───────────┬──────────┘
                                                             ▼           ▼           ▼
                                                     🤖 LLMs        📚 Chroma      🗄️ SQL database
                                                     Groq/Gemini   (meaning      (invoice & contract
                                                     app/llm.py     search)       numbers)
```

- The **UI** never does AI work. It only calls the **API**, exactly like a phone app would.
- The **API** checks your login, then starts one of **two LangGraph workflows**.
- The workflows use **LLMs** (the brains), **Chroma** (search by meaning) and a **SQL database** (exact numbers).

---

## 3. Journey A: you upload an invoice

You drop `invoice_xyz_logistics.pdf` into the **Documents** tab.

| # | What happens | File | Why / how |
|---|---|---|---|
| 1 | The UI sends the file to `POST /documents` with your token | `ui/app.py` → `app/api/main.py` | The API checks the token (`app/api/auth.py`), the size (max 10 MB) and the type |
| 2 | The file is saved with a unique name, and a row is created in the `documents` table (status `processing`) | `app/services.py`, `app/database.py` | Two files called `invoice.pdf` never overwrite each other |
| 3 | **Workflow 1** starts | `app/agents/ingest_graph.py` | A LangGraph graph: a flowchart of steps that share one "notebook" (the **state**) |
| 4 | **load**: get the text out | `app/documents.py` | Digital PDF → PyPDF reads the text. Image/scan → **OCR** (RapidOCR) reads the pixels. `.txt` → just read |
| 5 | **classify**: what type is it? | `app/classifier.py` | A small **ML model** (TF-IDF + Logistic Regression, trained on 500 examples) answers in ~1 ms. Only if it is less than 60% sure, the **LLM** decides. If the LLM is down, the ML guess is used |
| 6 | **extract**: fill in a form | `app/extraction.py`, `app/schemas.py` | The LLM must return an exact **Pydantic form** (`InvoiceData`: number, vendor, dates, total, status). That's **structured output**: data, not chatty text |
| 7 | **big invoice?** | `needs_approval()` in `ingest_graph.py` | Rule from `.env`: above `APPROVAL_THRESHOLD` (₹1,00,000) a human must approve. This one is ₹1,85,000 |
| 8 | ⏸️ **human_review**: the graph PAUSES | `interrupt()` in `ingest_graph.py` | Status becomes `pending_approval`. The state is saved by the **checkpointer** (`app/agents/memory.py`, a SQLite file), so it can wait hours, even through a restart |
| 9 | You click **Approve** in the UI → `POST /documents/{id}/review` | `app/services.py` | The graph **resumes** with `Command(resume={"approved": True})`. Reject → status `rejected`, nothing saved |
| 10 | **save**: write clean rows | `save_node` | The invoice goes into the `invoices` table (for the SQL agent). Old rows of the same document are deleted first, so a retry never counts twice |
| 11 | **index**: make it searchable | `app/vectorstore.py` | Text → **chunks** of ~800 characters (100 overlap) → **embeddings** (384 numbers per chunk, a free local Hugging Face model) → stored in **Chroma** with labels (`document_id`, `doc_type`, `source`, `page`) |
| 12 | Status `ready` ✅ | | If any step fails (for example every free model is at its limit), the status becomes `failed` instead of crashing |

**The key idea:** every document is stored **twice**.
- As **numbers** in SQL tables, for exact maths (*"total unpaid?"*).
- As **meaning** in Chroma, for questions about the text (*"what is the notice period?"*).

---

## 4. Journey B: you ask a question

You type: **"How much do we owe in total for unpaid invoices?"**

| # | What happens | File | Why / how |
|---|---|---|---|
| 1 | The UI sends `POST /chat` with your message + a `thread_id` | `ui/app.py` → `app/api/main.py` | The same `thread_id` = the same conversation = **memory**. Your PII (emails, phones) is masked before logging (`app/guardrails.py`) |
| 2 | **Workflow 2** starts | `app/agents/chat_graph.py` | Another LangGraph graph, saved by the same checkpointer |
| 3 | 🛡️ **guard**: is this an attack? | `app/guardrails.py` | Layer 1: pattern rules (*"ignore all previous instructions"*). Layer 2: **Llama Prompt Guard**, a tiny free model on Groq. An attack gets a polite refusal and stops here |
| 4 | 🧠 **supervisor**: who should answer? | `supervisor_node` | An LLM reads the message and fills a small form (`Route`: `next` + `reason`). Numbers/totals → `sql_agent`. This is the **supervisor pattern** (like hospital reception) |
| 5 | 🔢 **sql_agent** works | `app/agents/specialists.py`, `app/agents/tools.py` | An **agent** = LLM + tools + rules, in a loop (**ReAct**: think → use a tool → read → think...). It calls `get_database_schema`, writes `SELECT SUM(total_amount) FROM invoices WHERE payment_status='unpaid'`, and calls `run_sql_query` |
| 6 | 🔒 the SQL is checked twice | `run_sql_query` in `tools.py` | Layer 1: only one `SELECT`, no dangerous words. Layer 2: the database itself is switched to read-only and everything is rolled back. Max 50 rows |
| 7 | The agent writes the answer: **"INR 2,46,500 (INV-2026-001, XYZ-INV-0142, GL-5521)"** | | Maths is done by SQL, never "in the LLM's head", so it is exact |
| 8 | Only the final answer is kept in the chat history; the reply goes back with `agent: "sql_agent"` | `run_specialist()` | The UI shows the badge *"answered by SQL Agent"* and that agent's card glows in the sidebar |

**Other routes:**
- **"What is the notice period in the XYZ contract?"** → `rag_agent` → tool `search_documents` → `app/retrieval.py`:
  1. **Vector search** (by meaning, top 10) **+ BM25** (by exact keywords, top 10).
  2. Merge with **Reciprocal Rank Fusion** (chunks high in either list win).
  3. **Rerank** with a cross-encoder (a small model that reads question + chunk together) → best 4 chunks.
  4. The LLM answers **only from those chunks** and cites them: *(Source: contract_xyz_logistics.pdf, page 1)*.

  This is **RAG** = an open-book exam: look it up first, then answer.
- **"Summarise the CloudNet contract"** → `summarizer_agent` → `list_documents` + `get_document_text` → 3-6 bullet points.
- **"Hi, what can you do?"** → `general` → a short friendly reply, no tools.

---

## 5. What keeps it working on free tiers (fallbacks)

| If this fails... | ...this happens instead | Where |
|---|---|---|
| Groq's main model hits its ~100/day limit | next model: gpt-oss-120b → qwen3.8-27b → gpt-oss-20b → Gemini 3.5 flash-lite → Gemini 3.1 flash-lite | `app/llm.py` (`model_chain`, `resilient`) + `ModelFallbackMiddleware` for agents |
| A provider has no key in `.env` | it is skipped (no wasted calls) | `model_chain()` |
| Every model is down | friendly **503** *"all free models are busy, try again in a minute"* | `app/api/main.py` |
| Prompt Guard is down | the pattern rules still protect | `app/guardrails.py` |
| The classifier's LLM is down | the ML model's best guess | `app/classifier.py` |
| The reranker can't load | the fused search order | `app/retrieval.py` |
| No LangSmith key | tracing switches itself off | `app/config.py` |
| An upload failed | `load_samples` retries it next time | `scripts/load_samples.py` |

**Analogy:** a row of spare tyres. The car keeps driving.

---

## 6. Every folder in one line

| Folder / file | What it is |
|---|---|
| `app/config.py` | Reads `.env` once. Every setting (keys, model names, thresholds) lives here. Nothing is hard-coded |
| `app/llm.py` | The only place LLMs are created (+ the fallback chain) |
| `app/documents.py` · `classifier.py` · `extraction.py` · `schemas.py` | Read → classify → extract (the building blocks of Workflow 1) |
| `app/vectorstore.py` · `retrieval.py` | RAG: store chunks in Chroma; hybrid search + rerank |
| `app/agents/` | The two LangGraph workflows, the 3 specialist agents, their tools, the checkpointer |
| `app/database.py` | SQLAlchemy tables: `documents`, `invoices`, `contracts` (SQLite locally, PostgreSQL in Docker) |
| `app/guardrails.py` | Prompt-injection detection + PII masking |
| `app/api/` | FastAPI endpoints + JWT login |
| `app/services.py` | Upload / review / delete, shared by the API, scripts and MCP server |
| `app/mcp_server.py` | Shares DocuMind's tools with any MCP app (Claude Desktop, Cursor...) |
| `ui/` | Streamlit web page + CSS (3D cube, glass cards). Tabs: Chat, Documents, Invoices, Agent Lab |
| `scripts/` | `check_setup` (is my computer ready?), `load_samples` (demo data), `eval_routing` (routing accuracy), `generate_sample_data` (made the sample PDFs), `start.sh` (Docker start) |
| `tests/` | 31 offline tests (API security, classifier accuracy, guardrails, SQL safety, fallback chain) + LLM-judged tests (`pytest -m llm`) |
| `data/` | 9 sample documents, 600-row training CSV, evaluation sets (QA + 24 routing questions) |
| `Dockerfile` · `docker-compose.yml` | One command runs the app + a real PostgreSQL |
| `.github/workflows/` | CI (lint + tests on every push) + one-click deploy to a free Hugging Face Space |
| `storage/` (not in Git) | Created while running: SQLite DB, Chroma index, uploads, checkpoints, trained classifier |

---

## 7. How we know it works (quality)

- **31 automatic tests** run on every push (GitHub Actions): logins, wrong tokens, bad files, attacks,
  PII masking, read-only SQL (including a test that switches off layer 1 to prove layer 2 works), the fallback chain.
- **LLM-as-judge tests** (`pytest -m llm`): another LLM grades answers for correctness and citations.
- **Routing accuracy**: 24 labelled questions → `python -m scripts.eval_routing` → 24/24 (100%).
- **Ragas** scores RAG quality (faithfulness, relevancy); **LangSmith** shows every step of every run.

---

## 8. The 30-second interview pitch

> "DocuMind is a multi-agent assistant for business documents. Uploads go through a LangGraph workflow:
> OCR or PDF parsing, a cheap ML classifier with an LLM fallback, Pydantic structured extraction, and a
> human-in-the-loop `interrupt` for high-value invoices, then the data goes into SQL and a Chroma vector
> index. Questions go through a guardrail, then a supervisor routes them to a RAG agent with hybrid
> search, reranking and citations, a read-only SQL agent for exact numbers, or a summarizer. It runs on
> free tiers with a five-model fallback chain, has a FastAPI + JWT backend, a Streamlit UI, an MCP server,
> 31 tests in CI, routing accuracy measured at 100% on a labelled set, and runs with one Docker command."

Next: `learning/README.md` → the study order, lesson by lesson.
