# 📚 How to study this repo (start here)

> DocuMind is **finished**. This page tells you **in what order** to read and run things so that you
> understand every part, from "what is a token?" to "explain your multi-agent system in an interview".
>
> Everything for learning lives in this `learning/` folder. The rest of the repo is the clean product.
> When you're done studying, ask Claude to **flush learning mode** (steps in `CLAUDE.md`).

---

## 🧭 The one rule

For every lesson: **read the doc section → run the script → look at the output → read the script's code.**
The scripts are short and every line has a simple comment. Never just read; always run.

```
learning/docs/NN_<topic>.md             → the explanation (what, why, analogy, interview Qs)
learning/lessons/phaseN_<topic>/stepN   → the small practice script for one idea
app/                                    → the REAL product, built from those ideas
```

---

## ⚙️ Day 0 — Set up (30–60 min)

1. Follow **`learning/docs/01_setup.md` → section 3** (Mac: install tools, clone, venv,
   `pip install -r learning/requirements.txt`, and the click-by-click steps for every free API key).
2. `python -m scripts.check_setup` → wait for 🎉.
3. Read **`learning/HOW_IT_WORKS.md`**: the whole project end to end in simple words (30 min).
4. Load the demo documents: `python -m scripts.load_samples` and then `python -m scripts.load_samples --approve`.
5. **See the finished product first** (so you know where you're going): follow
   `learning/docs/10_backend.md` → "Run the full app" (two terminals: API + UI), or `docker compose up --build`.
   Ask: *"How much do we owe in total?"*, *"What is the notice period in the XYZ contract?"*.

---

## 🗺️ Study order

| # | Read | Run | Time | You'll understand |
|---|---|---|---|---|
| 0 | `00_read_first.md` | — | 45 min | The big picture + every concept in plain words |
| 0+ | `../HOW_IT_WORKS.md` | — | 30 min | The BUILT project end to end: one upload + one question, file by file |
| 1 | `01_setup.md` | `scripts/check_setup.py` | 20 min | venv, `.env`, config, Git |
| 2 | `02_llm_basics.md` | `learning/lessons/phase1_llm_basics/` (6) | 2 h | Tokens, messages, temperature, streaming, prompting, a chatbot |
| 3 | `03_langchain_core.md` | `learning/lessons/phase2_langchain_core/` (5) | 2 h | Prompt templates, LCEL chains, structured output, tools, agents |
| 4 | `04_ml_nlp.md` | `learning/lessons/phase3_ml_nlp/` (6) | 2–3 h | Pandas, TF-IDF classifier, transformers, metrics, clustering |
| 5 | `05_rag.md` | `learning/lessons/phase4_rag/` (5) | 2–3 h | Loading, OCR, chunking, embeddings, vector DBs, RAG with citations |
| 6 | `06_advanced_rag.md` | `learning/lessons/phase5_advanced_rag/` (4) | 2 h | Metadata filters, hybrid search, reranking, query rewriting |
| 7 | `07_langgraph_basics.md` | `learning/lessons/phase6_langgraph_basics/` (4) | 2 h | State, nodes, edges, routing, a ReAct agent by hand |
| 8 | `08_langgraph_advanced.md` | `learning/lessons/phase7_langgraph_advanced/` (6) | 3 h | Memory, human approval, streaming, Send, long-term memory, subgraphs |
| 9 | `09_multi_agent.md` | `learning/lessons/phase8_multi_agent/` (3) + read `app/agents/` | 3 h | **The real app's brain**: ingest workflow + supervisor chat |
| 10 | `10_backend.md` | `learning/lessons/phase9_backend/` (3) + run API & UI | 2–3 h | FastAPI, JWT auth, SQLAlchemy, PostgreSQL, Streamlit |
| 11 | `11_evaluation_safety.md` | `learning/lessons/phase10_evaluation/` (5) + `scripts/eval_routing.py` + `pytest` | 2–3 h | LangSmith, LLM-as-judge, Ragas, guardrails, routing accuracy, tests |
| 12 | `12_extras.md` | `learning/lessons/phase11_extras/` (3) | 1–2 h | MCP, CrewAI vs LangGraph, Ollama, fine-tuning theory |
| 13 | `13_deployment.md` | `docker compose up --build` | 2 h | Docker, compose, CI, free live demo |
| 14 | `14_interview_prep.md` | — | 2–3 h | Pitch, architecture, resume bullets, Q&A, system design |

**Total: about 30–35 hours.** A good pace: 2 lessons per day → done in about a week.

Run any script from the project folder with the venv on, e.g.:
```bash
python -m learning.lessons.phase4_rag.step2_chunking
```

---

## 💡 Tips that save you time

- **Free-tier limits.** Groq allows ~100 requests per day **per model** and ~8,000 tokens per minute.
  DocuMind automatically falls back to other models (see `app/llm.py`). If everything says
  "rate limit", switch the whole app to Gemini for a while: in `.env` set `LLM_PROVIDER=gemini`,
  or wait (limits reset). Lessons that make many calls (Ragas, LangSmith evaluate) are marked.
- **Gemini "503 / 504 busy"** = Google's free servers are busy. Just run again.
- **Model not found (404)?** Free model names get retired. Pick a new one from the provider's list and
  update `GROQ_MODEL` / `GEMINI_MODEL` in `.env`.
- **"No documents" answers?** Run `python -m scripts.load_samples` first.
- **Start fresh?** Delete the `storage/` folder (it's re-created automatically) and load the samples again.
- **LangSmith:** after running anything, open smith.langchain.com → Tracing → **documind** and click a
  run. Seeing every step from the inside is the fastest way to understand agents.
- Each lesson ends with **✍️ Try it yourself** — do at least 2 exercises. Breaking things teaches a lot.
- Each lesson ends with **🎤 Interview questions** — answer them **out loud** before reading the answer.

---

## 🤖 Studying with Claude

Give a Claude session this repo (the GitHub link is enough). It reads `CLAUDE.md` + `learning/TUTOR.md`, sets up
your device step by step (including every API key) and teaches in the same simple style.
Good things to ask:
- *"Explain `app/agents/chat_graph.py` line by line, simply."*
- *"Quiz me on `06_advanced_rag.md` with 5 interview questions."*
- *"I ran step3_reranking and got this output: … what does it mean?"*
- *"Give me a small exercise to change the supervisor so it can route to a new agent."*
