# CLAUDE.md — project guide

DocuMind is a multi-agent AI assistant for business documents (invoices, contracts, resumes, policies),
built with LangChain v1, LangGraph, FastAPI and Streamlit, running on free tiers only. See `README.md`.

## 🎓 Learning mode (temporary)
The repo owner is studying this project for **AI/ML Engineer (GenAI & Agentic AI)** interviews.
**If the `learning/` folder exists, read `learning/TUTOR.md` first and act as their tutor as described there.**

To **flush learning mode** when the owner asks: delete the `learning/` folder, delete this
"Learning mode" section, and remove `learning/` from `.dockerignore` and from `ignore_patterns` in
`.github/workflows/deploy-hf-space.yml`. Nothing in `app/`, `ui/`, `scripts/` or `tests/` depends on it.

---

## What it does
1. **Ingest workflow** (`app/agents/ingest_graph.py`, LangGraph): load (PDF / OCR / txt) → classify
   (TF-IDF + LogisticRegression, LLM fallback below 0.60 confidence) → extract (Pydantic structured output)
   → `interrupt()` human review if invoice > `APPROVAL_THRESHOLD` → save to DB → index in Chroma.
2. **Chat workflow** (`app/agents/chat_graph.py`): guard (prompt-injection check) → supervisor
   (structured-output router) → `rag_agent` (hybrid search + rerank + citations) / `sql_agent` (read-only SQL)
   / `summarizer_agent` / general. SQLite checkpointer = memory per `thread_id`.
   `route_question()` runs only guard + supervisor (used by `POST /route`, the Agent Lab tab and `scripts/eval_routing.py`).
3. **Interfaces:** FastAPI + JWT (`app/api/`), Streamlit UI (`ui/app.py` + `ui/style.css`), MCP server (`app/mcp_server.py`).
4. **Quality & delivery:** pytest (`llm` marker for LLM-judged tests), routing test set `data/eval/routing_dataset.json`,
   LangSmith tracing, Dockerfile + docker-compose (app + PostgreSQL), GitHub Actions CI, HF Spaces workflow.

## Conventions
- Settings only via `from app.config import settings`; every new setting goes into `app/config.py` **and** `.env.example`.
- LLMs only via `app/llm.py`: `get_llm()` for one model, `resilient()` for the fallback chain,
  `fallback_models()` for agent middleware. Model names live in `.env`, never hard-coded.
  Chain (Dec 2026): Groq `openai/gpt-oss-120b` → `qwen/qwen3.8-27b` → `openai/gpt-oss-20b` → Gemini
  `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`. Every model call has `timeout` + `max_retries`.
- Every external dependency degrades gracefully: Prompt Guard → regex rules; classifier LLM → ML guess;
  reranker → fused order; all LLMs down → HTTP 503 with a friendly message; failed ingestions are retried by `load_samples`.
- Use LangChain v1 / LangGraph v1 APIs (`create_agent`, `init_chat_model`, `StateGraph`, `interrupt`, `Command`);
  no legacy chains. Pinned: langchain 1.7.1, langgraph 1.3.6, langchain-core 1.9.7.
- Dependencies pinned with `==`: runtime in `requirements.txt`, dev tools in `requirements-dev.txt`.
- Zero cost: only free tiers, nothing that needs a credit card. The owner now works on **macOS (Apple Silicon, zsh)**; keep code and docs cross-platform (CI runs on Linux).
- Generated data (`storage/`) is gitignored; the app must work on a fresh clone.

## Commands
```powershell
python -m scripts.check_setup                  # keys, models, database
python -m scripts.load_samples; python -m scripts.load_samples --approve
uvicorn app.api.main:app --reload              # API → http://localhost:8000/docs
streamlit run ui/app.py                        # UI  → http://localhost:8501 (admin / documind123)
docker compose up --build                      # app + PostgreSQL → http://localhost:7860
pytest ; ruff check . ; python -m scripts.eval_routing
```

## Known constraints
- Groq free tier: ~100 requests/day per model, ~8k tokens/min. Gemini free tier is sometimes "busy" (503).
- LangSmith: `LANGSMITH_ENDPOINT` must match the account's region (owner's account: AWS endpoint).
- Groq structured output rejects `null` for required fields → extraction schemas use optional fields.
