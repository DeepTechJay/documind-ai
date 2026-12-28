# 🧠 DocuMind

**A multi-agent AI assistant for business documents.**
Upload invoices, contracts, resumes or policies. DocuMind reads them (OCR if needed), classifies them, pulls out key details into a database, and answers your questions about them with sources.

> 🎓 This is also a **learning project**. Every step is explained in very simple language in [`docs/`](docs/).
> 💸 It runs **100% free**: free LLM APIs (Groq, Gemini), local open-source models, and local databases.

---

## ✨ What it does (when finished)

| Feature | How |
|---|---|
| Read PDFs and scanned images | Document loaders + OCR |
| Classify documents | Scikit-learn + Hugging Face transformer |
| Extract key details | LLM structured output → PostgreSQL |
| Answer questions with sources | RAG + ChromaDB |
| Answer number questions ("total unpaid?") | SQL agent |
| Route each question to the right specialist | LangGraph supervisor (multi-agent) |
| Ask a human before risky actions | LangGraph human-in-the-loop |
| Remember conversations | LangGraph memory (checkpointer) |
| Use it from any app | FastAPI REST API |
| Measure answer quality | LangSmith, Ragas, DeepEval |
| Run anywhere | Docker + GitHub Actions |

## 🧰 Tech stack

Python · LangChain · LangGraph · Groq / Gemini / Ollama · Hugging Face · ChromaDB / FAISS · Scikit-learn · Pandas · FastAPI · PostgreSQL · Docker · LangSmith · Ragas · DeepEval · MCP · CrewAI

## 📍 Progress

See the roadmap in [`CLAUDE.md`](CLAUDE.md#roadmap--progress).

---

## 🚀 Run it on a new computer

**You need:** Python 3.12, Git, and Docker Desktop.

```powershell
# 1. Download the project
git clone <your-repo-url> documind
cd documind

# 2. Create a private Python space for this project, and switch it on
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate           # Mac / Linux

# 3. Install all packages (exact versions)
pip install -r requirements.txt

# 4. Create your secrets file, then paste your free API keys into it
copy .env.example .env                # Windows
# cp .env.example .env                # Mac / Linux

# 5. Check that everything works
python -m scripts.check_setup
```

When the check shows 🎉, you're ready.

**Free keys you need:** [Groq](https://console.groq.com/keys) · [Google AI Studio](https://aistudio.google.com/apikey) · [LangSmith](https://smith.langchain.com) · [Hugging Face](https://huggingface.co/settings/tokens) (none of them asks for a credit card).

## 📁 Folder structure

```
documind/
├── app/            → the real DocuMind application code
├── scripts/        → helper scripts (e.g. setup checker)
├── docs/           → simple-language lessons, one per phase
├── .env.example    → template for your secret keys
├── requirements.txt→ exact Python packages
└── CLAUDE.md       → guide for Claude (AI tutor) + roadmap
```
New folders are added only when a phase needs them.
