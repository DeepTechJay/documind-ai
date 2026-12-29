# Phase 13 — Interview Prep: explain DocuMind like a pro 🎤

> **Goal:** be able to explain **what you built, why, and how**, answer concept questions in simple
> words, and handle a system-design question. Read this **last**, after the other lessons.

**How to study this phase:** read a section → close the file → say the answers **out loud** in your own
words. If you get stuck, open the lesson that the answer points to (e.g. `→ 05_rag.md`).

---

## 1. Your project pitch

### 30-second version (memorise the shape, not the words)
> "I built **DocuMind**, a multi-agent assistant for business documents like invoices, contracts,
> resumes and policies. You upload a PDF or a scanned image. A **LangGraph workflow** reads it with OCR,
> classifies it with a **scikit-learn model** (falling back to an LLM when unsure), extracts fields into
> **PostgreSQL** with **structured output**, and indexes it in **ChromaDB**. High-value invoices pause for
> **human approval**. Then a **supervisor agent** routes questions to a **RAG agent** with citations, a
> **SQL agent** for numbers, or a summarizer. It has a **FastAPI** backend with JWT auth, a Streamlit UI,
> **prompt-injection guardrails**, **LangSmith** tracing, **Ragas** evaluation, an **MCP server**, Docker
> and CI. And it runs entirely on **free tiers**."

### 2-minute version: add these
- **Problem:** companies copy data from documents into Excel by hand and search folders for answers.
- **Two workflows:** ① ingestion (load → classify → extract → approve → save → index) ② chat
  (guard → supervisor → specialist agent).
- **One hard problem you solved** (pick one, tell it as a story, see §4).
- **How you measured quality:** LLM-as-judge 5.0/5 on the test set, Ragas scores, LangSmith experiments.

---

## 2. Architecture (draw this on a whiteboard)

```
                ┌──────────── Streamlit UI (ui/app.py) ────────────┐
                │      login · chat · upload/approve · invoices    │
                └───────────────────────┬──────────────────────────┘
                                        │ HTTP + JWT
                          FastAPI (app/api/main.py)
                 ┌──────────────────────┴───────────────────────┐
        Workflow 1: INGEST (LangGraph)                Workflow 2: CHAT (LangGraph)
  load → classify → extract ─┬─ save → index      guard → supervisor ─┬─ rag_agent ──► Chroma (hybrid + rerank)
   (OCR)  (TF-IDF    (Pydantic│                (injection   (structured ├─ sql_agent ──► PostgreSQL (read-only)
          +LLM)      output)  └ human_review     check)       output)  ├─ summarizer_agent
                                (interrupt)                            └─ general
            │                                         │
   PostgreSQL / SQLite (documents, invoices, contracts) · ChromaDB (chunks) · SQLite checkpoints (memory)
                          LangSmith traces every step · MCP server shares the tools
```

Full tour of the code: `09_multi_agent.md`. API and database: `10_backend.md`.

---

## 3. Resume bullets (copy, then adjust)

- Built **DocuMind**, a multi-agent document assistant (LangChain, **LangGraph**, FastAPI, PostgreSQL, ChromaDB) that ingests PDFs and scanned images, extracts structured data and answers questions with citations.
- Designed a **LangGraph supervisor** routing to RAG, SQL and summarizer agents, with **checkpointer memory** and **human-in-the-loop approval** (`interrupt`) for invoices above ₹1,00,000.
- Implemented **advanced RAG**: hybrid BM25 + vector search with Reciprocal Rank Fusion, cross-encoder **reranking**, metadata filters and source citations.
- Trained a **TF-IDF + Logistic Regression** classifier (scikit-learn) and compared it with a Hugging Face transformer; a hybrid fallback sends low-confidence documents to the LLM.
- Added **guardrails** (Llama Prompt Guard + pattern checks, PII masking, read-only SQL) and **evaluation** with LLM-as-judge, **Ragas** and **LangSmith** experiments.
- Shipped with **Docker Compose**, **GitHub Actions CI** (ruff + pytest) and an **MCP server**; ran fully on free tiers with automatic **model fallbacks** to survive rate limits.

---

## 4. Stories: "Tell me about a challenge you faced"

Use **STAR**: Situation → Task → Action → Result. Real things that happened while building:

1. **Free-tier rate limits.** *S:* Groq allows ~100 requests/day per model; the app stopped mid-demo.
   *A:* I built `resilient()` (`with_fallbacks`) and `ModelFallbackMiddleware` so calls fall back
   gpt-oss-120b → qwen → gpt-oss-20b → Gemini. Ragas ran one job at a time to stay under 8k tokens/min.
   *R:* The app keeps working when a model is exhausted. → `03_langchain_core.md`, `11_evaluation_safety.md`
2. **Data leakage in the classifier.** *S:* the training CSV has 100 duplicate rows (real data always has
   some; ours were added on purpose to practise this). *A:* EDA found them; I removed duplicates BEFORE the
   train/test split, otherwise the same text sits in both and the score looks too good. *R:* honest accuracy,
   and I learned to check for leakage first. → `04_ml_nlp.md`
3. **Retired model names.** Free models disappear (404 errors). Model names live in `.env`, not code,
   so the fix was a one-line config change. → `01_setup.md`
4. **Structured output failures.** Some models sent `null` for required fields and the tool call was
   rejected. I made schema fields optional and let the LLM fill what's present. → `03_langchain_core.md`
5. **Prompt injection in documents.** A document can contain "ignore previous instructions". Defence in
   depth: Prompt Guard model + regex, delimiters, "treat document text as data", read-only SQL tool,
   least-privilege tools per agent. → `11_evaluation_safety.md`

---

## 5. Concept questions — quick answers (with where to revise)

### LLM basics → `02_llm_basics.md`
| Question | Simple answer |
|---|---|
| What is an LLM? | A model trained on huge text to predict the next token; that lets it answer, summarise, write code. |
| Token? | A piece of text (~¾ word). Limits and prices are in tokens. |
| Context window? | The maximum tokens the model can read at once (prompt + history + answer). |
| Temperature? | Randomness. 0 = consistent (extraction), higher = creative. |
| Hallucination? | The model confidently says something false. Reduce with RAG, "only from context", citations, evals. |
| Stateless? | LLMs don't remember; the app resends history (LangGraph checkpointer). |

### LangChain → `03_langchain_core.md`
| Question | Simple answer |
|---|---|
| What is LangChain? | A toolkit of building blocks (models, prompts, retrievers, tools) with one common interface. |
| LCEL / `\|`? | Pipe blocks together: `prompt \| llm \| parser`. Every block is a Runnable with invoke/stream/batch. |
| Structured output? | `llm.with_structured_output(PydanticModel)` → a typed object instead of free text. |
| Tool calling? | The LLM replies "call `tool(args)`"; our code runs it and sends back the result. |
| Agent? | An LLM in a loop: think → call tool → read result → repeat → answer (ReAct). `create_agent`. |

### ML / NLP → `04_ml_nlp.md`
| Question | Simple answer |
|---|---|
| TF-IDF? | Word scores: frequent in this document but rare overall = important. |
| Why classic ML when we have LLMs? | Faster, free, offline, predictable. Use the LLM only when the model is unsure. |
| Precision vs recall? | Precision: of what I flagged, how much was right. Recall: of all real ones, how many I found. |
| Overfitting? | Memorising training data, failing on new data. Check with a test set / cross-validation. |
| Embedding vs TF-IDF? | TF-IDF counts words; embeddings capture meaning ("car" ≈ "vehicle"). |

### RAG → `05_rag.md`, `06_advanced_rag.md`
| Question | Simple answer |
|---|---|
| What is RAG? | Find relevant chunks of your documents, then let the LLM answer using only them. Open-book exam. |
| Why chunk? | Smaller pieces = more precise search and they fit the context window. Overlap keeps sentences whole. |
| Vector DB? | Stores embeddings and finds the most similar ones fast (Chroma, FAISS, Pinecone). |
| Hybrid search? | Keyword (BM25) + meaning (vector), merged with Reciprocal Rank Fusion. Catches exact codes and synonyms. |
| Reranking? | A cross-encoder re-reads question + each chunk together and re-sorts. Slower, more accurate, so only on top results. |
| How do you evaluate RAG? | Retrieval (context precision/recall) and generation (faithfulness, answer relevancy) — Ragas. |

### LangGraph & agents → `07_…`, `08_…`, `09_multi_agent.md`
| Question | Simple answer |
|---|---|
| Why LangGraph? | Real workflows need loops, branches, shared state, memory, pauses for humans. A graph gives control. |
| State / node / edge? | State = shared notebook. Node = a function that updates it. Edge = which node runs next. |
| Checkpointer? | Saves state after every step per `thread_id` → memory, resume after crash, time travel. |
| Human-in-the-loop? | `interrupt()` pauses the graph; `Command(resume=...)` continues with the human's answer. |
| Supervisor pattern? | A router LLM picks the right specialist agent; each specialist has a small prompt and few tools. |
| Short vs long-term memory? | Short = this conversation (checkpointer). Long = facts across conversations (store). |

### Backend, safety, deployment → `10_…`, `11_…`, `13_…`
| Question | Simple answer |
|---|---|
| Why FastAPI? | Fast, async, automatic validation with Pydantic and auto docs at `/docs`. |
| JWT? | A signed token proving who you are; sent with each request instead of the password. |
| Prompt injection? | Text that tries to override instructions. Direct (user) or indirect (inside a document). |
| How do you stop SQL agent damage? | Read-only checks (SELECT only, no `;`, forbidden words), row limit, least privilege. |
| MCP? | A standard plug for AI tools: one server, usable by any MCP client (Claude Desktop, Cursor, our agent). |
| Docker / CI? | Same environment everywhere / robot that tests every push. |

---

## 6. System design question

**"Design a system that lets employees ask questions over 1 million company documents."**
Answer in this order (it's DocuMind, scaled up):

1. **Clarify:** users? document types? freshness? accuracy vs speed? permissions (who can see what)?
2. **Ingestion pipeline (async):** upload → queue (e.g. a job queue) → workers: OCR, classify, chunk,
   embed → vector DB + metadata DB. Re-index on change. Idempotent jobs.
3. **Storage:** object storage for files (S3), PostgreSQL for metadata/extracted fields, a managed or
   self-hosted vector DB (Pinecone/Weaviate/pgvector) with **metadata filters for permissions**.
4. **Query path:** auth → guardrails → query rewriting → hybrid search → rerank → LLM with citations →
   output checks. Cache frequent questions.
5. **Agents:** supervisor routes to RAG / SQL / summarizer; tools with least privilege.
6. **Quality:** eval dataset, LLM-as-judge + Ragas in CI for prompt changes, tracing (LangSmith),
   user feedback (👍/👎) into the dataset.
7. **Scale & cost:** stateless API replicas behind a load balancer, batch embeddings, smaller/cheaper
   models for routing, big model only for hard answers, fallbacks across providers, rate limiting.
8. **Security:** SSO/JWT, per-document access control enforced in retrieval, PII masking, audit logs.

---

## 7. Tricky questions to practise

1. *Your RAG gives a wrong answer. How do you debug?* → Look at the trace: were the right chunks
   retrieved? If no → retrieval (chunking, hybrid, k, filters). If yes → generation (prompt, model).
2. *How do you reduce LLM cost/latency?* → Smaller models for simple steps, caching, fewer tokens
   (trim history, shorter context), streaming for perceived speed, batch calls, classic ML first.
3. *Fine-tuning or RAG?* → RAG for knowledge that changes / needs citations. Fine-tuning for style,
   format or a narrow skill. Often both. → `12_extras.md`
4. *How do you know your agent is good?* → A test set with reference answers, automated judges,
   tracing in production, and human review of failures.
5. *What happens if the LLM provider goes down?* → Fallback models/providers (`resilient()`), timeouts,
   retries, graceful error messages.
6. *What would you improve next?* → Async ingestion queue, per-user document permissions, streaming
   answers in the UI, pgvector to keep everything in Postgres, eval in CI on prompt changes.

---

## 8. Final checklist before the interview ✅

- [ ] I can draw the architecture (§2) from memory.
- [ ] I can run the demo: `docker compose up` → upload → approve → chat (→ `13_deployment.md`).
- [ ] I can explain each folder of the repo in one sentence (→ `README.md`).
- [ ] I can tell 2 STAR stories (§4).
- [ ] I answered every table in §5 out loud.
- [ ] I practised the system design answer (§6) once in 5 minutes.
- [ ] My GitHub README shows the live demo link and the green CI badge.
