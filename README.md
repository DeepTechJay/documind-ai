# 🧠 DocuMind

[![CI](https://github.com/DeepTechJay/documind-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/DeepTechJay/documind-ai/actions/workflows/ci.yml)

**A multi-agent AI assistant for business documents.**
Upload invoices, contracts, resumes or policies. DocuMind reads them (OCR for scans), classifies them,
pulls key details into a database, asks a human before accepting big invoices, and answers your
questions with sources, from text **or** from numbers.

> 🎓 Also a **learning project**: every concept is explained in very simple language in [`docs/`](docs/),
> with small practice scripts in [`learn/`](learn/). **Start with [`docs/HOW_TO_STUDY.md`](docs/HOW_TO_STUDY.md).**
> 💸 Runs **100% free**: free LLM APIs (Groq, Gemini), local open-source models, local databases. No credit card.

---

## ✨ What it does

| Feature | How |
|---|---|
| Read PDFs and scanned images | PyPDF loader + RapidOCR |
| Classify documents | TF-IDF + Logistic Regression (scikit-learn), LLM fallback when unsure |
| Extract key details | LLM structured output (Pydantic) → PostgreSQL / SQLite |
| Ask a human before risky actions | LangGraph `interrupt()` for invoices above ₹1,00,000 |
| Answer questions with sources | RAG: hybrid search (BM25 + vectors) + reranking + citations, ChromaDB |
| Answer number questions ("total unpaid?") | SQL agent with a read-only SQL tool |
| Route each question to the right specialist | LangGraph supervisor → RAG / SQL / Summarizer agents |
| Remember conversations | LangGraph checkpointer (SQLite) |
| Block prompt injection, hide personal data | Llama Prompt Guard + patterns, PII masking |
| Survive free-tier rate limits | Automatic model fallbacks (Groq → Groq → Gemini) |
| Use it from any app | FastAPI REST API (JWT login) + Streamlit UI + MCP server |
| Measure answer quality | LangSmith tracing & experiments, LLM-as-judge, Ragas, pytest |
| Check the supervisor picks the right agent | Agent Lab tab + labelled routing test set (24 messages, 100%) |
| Modern UI | Dark glass theme, CSS 3D cube & tilt cards, live agent network, quick tests per agent |
| Run anywhere | Docker Compose + GitHub Actions CI + Hugging Face Spaces |

## 🏗️ Architecture

```
   Streamlit UI ──HTTP+JWT──► FastAPI
                                │
        ┌───────────────────────┴────────────────────────┐
  INGEST workflow (LangGraph)                  CHAT workflow (LangGraph)
  load → classify → extract → [human approval?]  guard → supervisor ─┬─► RAG agent ─► ChromaDB
                     → save → index                                  ├─► SQL agent ─► PostgreSQL
                                                                     ├─► Summarizer agent
                                                                     └─► general answer
```
Details: [`docs/09_multi_agent.md`](docs/09_multi_agent.md).

## 🧰 Tech stack

Python 3.12 · LangChain 1.7 · LangGraph 1.3 · Groq / Gemini / Ollama · Hugging Face (sentence-transformers) ·
ChromaDB / FAISS · scikit-learn · Pandas · FastAPI · SQLAlchemy · PostgreSQL · Streamlit · LangSmith ·
Ragas · MCP · CrewAI (comparison) · Docker · GitHub Actions

---

## 🚀 Run it on a new computer

**You need:** Python 3.12, Git. Optional: Docker Desktop (for PostgreSQL / one-command run).
**Free keys:** [Groq](https://console.groq.com/keys) · [Google AI Studio](https://aistudio.google.com/apikey) ·
[LangSmith](https://smith.langchain.com) · [Hugging Face](https://huggingface.co/settings/tokens) (no credit card).

```powershell
# 1. Download the project
git clone https://github.com/DeepTechJay/documind-ai.git
cd documind-ai

# 2. Create a private Python space for this project, and switch it on
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Mac/Linux: source .venv/bin/activate

# 3. Install all packages (exact versions; takes 5-15 minutes the first time)
pip install -r requirements-dev.txt

# 4. Create your secrets file, then open it and paste your free API keys
copy .env.example .env                # Mac/Linux: cp .env.example .env

# 5. Check that everything works (wait for 🎉)
python -m scripts.check_setup

# 6. Load the 9 sample documents (and approve the big invoice that waits for a human)
python -m scripts.load_samples
python -m scripts.load_samples --approve
```

### ▶️ Start the app (two PowerShell terminals, venv on in both)
```powershell
uvicorn app.api.main:app --reload      # terminal 1: the API  → http://localhost:8000/docs
streamlit run ui/app.py                # terminal 2: the UI   → http://localhost:8501
```
Log in with **admin / documind123**, then try:
*"How much do we owe in total?"* · *"What is the notice period in the XYZ Logistics contract?"* ·
*"Summarise the leave policy"* · upload your own PDF in the **Documents** tab.

### 🐳 Or: everything with Docker (app + PostgreSQL, one command)
```powershell
docker compose up --build              # then open http://localhost:7860
```

### 🧪 Tests
```powershell
pytest            # fast tests, no API keys needed (these run in CI)
pytest -m llm     # extra tests that call a real LLM
ruff check .      # code style
```

---

## 📁 Folder structure

```
documind-ai/
├── app/                    → the real application
│   ├── config.py, llm.py   → settings (.env) and the ONE place LLMs come from (+ fallbacks)
│   ├── documents.py        → load PDFs / images (OCR) / text
│   ├── classifier.py       → TF-IDF + Logistic Regression document classifier
│   ├── schemas.py          → Pydantic shapes of the data we extract
│   ├── extraction.py       → LLM structured-output extraction
│   ├── vectorstore.py      → chunking + embeddings + ChromaDB
│   ├── retrieval.py        → hybrid search + reranking
│   ├── guardrails.py       → prompt-injection detection + PII masking
│   ├── database.py         → SQLAlchemy models (PostgreSQL or SQLite)
│   ├── services.py         → upload / review / delete (used by the API)
│   ├── mcp_server.py       → DocuMind's tools as an MCP server
│   ├── agents/             → LangGraph workflows: ingest_graph, chat_graph, specialists, tools, memory
│   └── api/                → FastAPI app + JWT auth
├── ui/app.py               → Streamlit web UI
├── learn/                  → practice scripts, one folder per phase (phase1 … phase11)
├── docs/                   → simple-language lessons (start: HOW_TO_STUDY.md)
├── data/                   → sample documents, classifier training data, evaluation questions
├── scripts/                → setup checker, sample loader, sample generator, Docker start script
├── tests/                  → pytest tests
├── Dockerfile, docker-compose.yml, .github/workflows/  → deployment and CI
├── requirements.txt        → packages the app needs (exact versions)
├── requirements-dev.txt    → + tests and learning extras
├── .env.example            → template for your secret keys
└── CLAUDE.md               → guide for Claude (AI tutor): teaching style, structure, notes
```
`storage/` (databases, vector store, uploads) and `outputs/` (charts) are created automatically and not uploaded.

## ⚠️ Free-tier notes
- Groq free tier: ~100 requests/day **per model**. DocuMind falls back automatically to other models.
  If all are used up, set `LLM_PROVIDER=gemini` in `.env` or wait for the reset.
- Free model names get retired sometimes. If you see "model not found", update `GROQ_MODEL` / `GEMINI_MODEL` in `.env`.
- LangSmith has regional servers. `LANGSMITH_ENDPOINT` must match the site you log in to (see `.env.example`).
