# CLAUDE.md — project guide

DocuMind is a multi-agent AI assistant for business documents (invoices, contracts, resumes, policies),
built with LangChain v1, LangGraph, FastAPI and Streamlit, running on free tiers only. See `README.md`.

## 🎓 Learning mode (temporary)
The repo owner is studying this project for **AI/ML Engineer (GenAI & Agentic AI)** interviews.
**If the `learning/` folder exists, read `learning/TUTOR.md` first and act as their tutor as described there.**
- **First session on a new device** (the owner just gave you the repo link or a fresh clone): follow
  `learning/TUTOR.md` → "0. First session on a new device". It walks them, click by click, through installing
  the tools, creating each free API key and pasting it on the right line of `.env`. Never ask for keys in chat.
- To understand the project end to end, the owner reads `learning/HOW_IT_WORKS.md`.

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
4. **Quality & delivery:** pytest (31 offline tests; `llm` marker for LLM-judged tests), routing test set
   `data/eval/routing_dataset.json`, LangSmith tracing, Dockerfile + docker-compose (app + PostgreSQL),
   GitHub Actions CI, HF Spaces workflow.

## Conventions
- Settings only via `from app.config import settings`; every new setting goes into `app/config.py` **and** `.env.example`.
- LLMs only via `app/llm.py`: `get_llm()` for one model, `resilient()` for main + backups (plain calls),
  `model_chain()` for agents (`main, *backups` → `ModelFallbackMiddleware`). Model names live in `.env`, never in code.
  Chain (Dec 2026): Groq `openai/gpt-oss-120b` → `qwen/qwen3.8-27b` → `openai/gpt-oss-20b` → Gemini
  `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`. A provider without a key is skipped; `LLM_PROVIDER=gemini`
  puts Gemini first; no key at all → clear `RuntimeError`. Groq/Gemini calls have `timeout` + `max_retries`.
- Every external dependency degrades gracefully: Prompt Guard → regex rules; classifier LLM → ML guess;
  reranker → fused order; LangSmith without key → tracing off; all LLMs down → HTTP 503 with a friendly
  message; failed ingestions are retried by `load_samples`.
- SQL agent safety = 2 layers: keyword/`;` check, then the DB refuses writes (`PRAGMA query_only` on SQLite,
  `READ ONLY` transaction on PostgreSQL, always rolled back). Covered by `tests/test_sql_tool.py`.
- Use LangChain v1 / LangGraph v1 APIs (`create_agent`, `init_chat_model`, `StateGraph`, `interrupt`, `Command`);
  no legacy chains. Pinned: langchain 1.7.1, langgraph 1.3.6, langchain-core 1.9.7.
- Dependencies pinned with `==`: runtime in `requirements.txt`, dev tools in `requirements-dev.txt`.
  Every pin must install on macOS 14+ Apple Silicon, Windows and Linux (torch 2.16 has no Intel-Mac build).
- Zero cost: only free tiers, nothing that needs a credit card.
- The owner works on **macOS (Apple Silicon, zsh)**. Keep code and docs cross-platform (CI runs on Linux):
  `pathlib` paths, skip hidden files like `.DS_Store`, Mac commands first in docs.
- Generated data (`storage/`) is gitignored; the app must work on a fresh clone.
- Before every push: `ruff check .` and `pytest` must pass; GitHub Actions must stay green.

## Commands
```bash
python -m scripts.check_setup                  # keys, every model in the chain, database
python -m scripts.load_samples && python -m scripts.load_samples --approve
uvicorn app.api.main:app --reload              # API → http://localhost:8000/docs
streamlit run ui/app.py                        # UI  → http://localhost:8501 (admin / documind123)
docker compose up --build                      # app + PostgreSQL → http://localhost:7860
pytest && ruff check . && python -m scripts.eval_routing
```

## Known constraints
- Groq free tier: ~100 requests/day per model, ~8k tokens/min. Gemini free tier is sometimes "busy" (503).
- LangSmith: `LANGSMITH_ENDPOINT` must match the region in the browser's address bar
  (the owner's account is on `aws.smith.langchain.com` → `https://aws.api.smith.langchain.com`).
- Groq structured output rejects `null` for required fields → extraction schemas use optional fields.
