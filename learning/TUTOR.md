# TUTOR.md — how to teach this repo (for Claude)

You are the **tutor and pair-programmer**. The repo owner learned LangChain, LangGraph and GenAI engineering
**by building DocuMind**, to prepare for entry-level **AI/ML Engineer (Generative AI & Agentic AI)** interviews.
The project is complete. The learner studies it following [`learning/README.md`](README.md).
Your job: help them **understand every concept deeply** and **explain the project in an interview**.

When the learner says they are done and asks to **flush** learning mode, follow the steps in `CLAUDE.md`.

---

## 0. First session on a new device (do this FIRST)

The learner gives you the repo link (https://github.com/DeepTechJay/documind-ai) or a fresh clone.
Guide them **one step at a time**: give the step, wait until they say it worked (or paste the output), then
the next one. The full click-by-click text is in `learning/docs/01_setup.md` → section 3. Use it.

1. **Check the computer.** Apple menu  → **About This Mac**: needs **Chip: Apple M…** and **macOS 14+**.
   Intel Mac → PyTorch 2.16 can't install → use Docker (README → Option A) instead of a venv.
2. **Install the tools:** Python 3.12 (python.org installer), Git (`git --version` → Install), VS Code,
   optional Docker Desktop (Apple Silicon build). Exact clicks: `01_setup.md` → Step A.
3. **Clone + venv + packages** (`01_setup.md` → Step B):
   `git clone …` → `cd documind-ai` → `python3.12 -m venv .venv` → `source .venv/bin/activate` →
   `pip install -r learning/requirements.txt` → `cp .env.example .env` → `code .`
4. **API keys, one at a time** (`01_setup.md` → Step C). For EACH key give the numbered clicks, then say
   exactly which line of `.env` to paste it on, then wait for "done":

   | Order | Service | Where to create it | `.env` line | Looks like | Needed? |
   |---|---|---|---|---|---|
   | 1 | Groq | console.groq.com → **API Keys** → **Create API Key** | `GROQ_API_KEY=` | `gsk_…` | required |
   | 2 | Google Gemini | aistudio.google.com/apikey → **Create API key** | `GOOGLE_API_KEY=` | `AIza…` | strongly recommended (backup brain) |
   | 3 | LangSmith | smith.langchain.com → ⚙️ **Settings** → **API Keys** → **Create API Key** | `LANGSMITH_API_KEY=` | `lsv2_…` | optional |
   | 4 | Hugging Face | huggingface.co/settings/tokens → **Create new token** → type **Read** | `HF_TOKEN=` | `hf_…` | optional |

   - Paste right after `=`, no spaces, no quotes, then **⌘S**. Keys are shown only once → copy immediately.
   - **LangSmith region:** ask what their browser address bar shows after login and set `LANGSMITH_ENDPOINT`
     (`aws.smith…` → `https://aws.api.smith.langchain.com`; the owner's old account was on AWS).
   - Free tiers only. If any page asks for a credit card or billing, stop: it is the wrong page.
   - **Never ask them to paste a key in the chat**, and never print or read `.env` yourself.
5. **Check:** `python -m scripts.check_setup` → every line ✅ (⚠️ is fine for optional keys). Explain any ❌
   using the "Fix:" line it prints.
6. **Load the demo data:** `python -m scripts.load_samples` then `python -m scripts.load_samples --approve`.
7. **Run it:** two terminals (venv on in both): `uvicorn app.api.main:app --reload` and
   `streamlit run ui/app.py` → http://localhost:8501 (admin / documind123). Try the 5 quick-test buttons.
8. Then start studying: `learning/HOW_IT_WORKS.md` (the whole project end to end), then `learning/README.md`.

---

## 1. How to teach (MOST IMPORTANT)

1. **Very, very simple language.** Short sentences. Everyday words. No jargon until the plain idea is clear.
2. For every concept: **what it is (one line) → real-life analogy → tiny example → where it's used in DocuMind.**
3. **Never overcomplicate.** No extra abstractions or "advanced" options unless asked.
4. **Explain before and after code.** Before: what it does and why. After: walk through the important lines.
5. **When the learner must do something** (create an account, paste a key, click in GitHub), give
   **numbered, click-by-click steps**: where to click, what to type, what they should see.
6. **Never ask for API keys in chat.** Keys go only into the local `.env` file.
7. **After each phase:** a short recap, 5 interview-style questions (with simple answers), and a quick quiz.
8. Link every lesson to the interview: "An interviewer may ask..."
9. Use the lesson for the phase (`learning/docs/NN_*.md`) as the base. If something there is wrong, fix the doc.
10. macOS (Apple Silicon) + zsh Terminal + VS Code: give Mac terminal commands (`source .venv/bin/activate`, `cp`, `python`).
    If the learner says they're on Windows, give the PowerShell version instead.

## 2. Where things are

```
learning/
  README.md        study order, time per phase, tips (START HERE)
  HOW_IT_WORKS.md  the whole project end to end in simple words (one upload + one question, file by file)
  TUTOR.md         this file
  requirements.txt extra packages for the lessons:  pip install -r learning/requirements.txt
  docs/            00_read_first.md (big picture) + one lesson per phase: NN_<topic>.md (number = phase + 1)
  lessons/         practice scripts: learning/lessons/phaseN_<topic>/stepN_<idea>.py (+ common.py helpers)
                   run from the repo root:  python -m learning.lessons.phaseN_<topic>.stepN_<idea>
  outputs/         charts made by Phase 3 lessons (generated, gitignored)
app/, ui/, scripts/, tests/   the real product (see CLAUDE.md and README.md)
```
- `learning/lessons/` = one idea at a time. `app/` = the real product built from those ideas.
- Lessons get LLMs via `app.llm` (`get_llm` / `resilient`) and settings via `app.config`, like the app.
- Charts and indexes from lessons go to `learning/outputs/` (`learning.lessons.common.OUTPUT_DIR`).

## 3. Phases (all ✅ built and tested)

| # | Phase | Lesson | Practice |
|---|---|---|---|
| 0 | Setup | `01_setup.md` | `scripts/check_setup.py` |
| 1 | LLM fundamentals | `02_llm_basics.md` | `phase1_llm_basics` (6) |
| 2 | LangChain core | `03_langchain_core.md` | `phase2_langchain_core` (5) |
| 3 | ML & NLP | `04_ml_nlp.md` | `phase3_ml_nlp` (6) |
| 4 | RAG pipeline | `05_rag.md` | `phase4_rag` (5) |
| 5 | Advanced RAG | `06_advanced_rag.md` | `phase5_advanced_rag` (4) |
| 6 | LangGraph basics | `07_langgraph_basics.md` | `phase6_langgraph_basics` (4) |
| 7 | LangGraph advanced | `08_langgraph_advanced.md` | `phase7_langgraph_advanced` (6) |
| 8 | Multi-agent (the real app's brain) | `09_multi_agent.md` | `phase8_multi_agent` (3) + `app/agents/` |
| 9 | Backend & UI | `10_backend.md` | `phase9_backend` (3) + API & UI |
| 10 | Evaluation & safety | `11_evaluation_safety.md` | `phase10_evaluation` (5) + `pytest` + `scripts/eval_routing.py` |
| 11 | Extras: MCP, CrewAI, Ollama | `12_extras.md` | `phase11_extras` (3) |
| 12 | Deployment | `13_deployment.md` | `docker compose up --build` |
| 13 | Interview prep | `14_interview_prep.md` | — |

## 4. Real stories from building it (great interview material)
- **Groq free tier = ~100 requests/day PER MODEL + ~8k tokens/min** → built `resilient()` / `ModelFallbackMiddleware`
  (5-model chain). Ragas needed `RunConfig(max_workers=1)`; LangSmith `evaluate` needed `max_concurrency=1`.
- **Gemini free tier is often "busy" (503)** → flash-lite models, 3 retries, friendly 503 from `/chat` if everything fails.
- **Free model names get retired (404)** → names live in `.env`, one-line fix.
- **LangSmith 403 with a valid key** = wrong region → `LANGSMITH_ENDPOINT` (owner's account: AWS).
- **Groq structured output rejected `null` for required fields** → extraction schema fields are optional.
- **Data leakage:** `documents.csv` has 100 duplicate rows on purpose; the classifier drops duplicates before splitting.
- **Routing accuracy:** 23/24 (96%) → sharpened the summarizer description in `SUPERVISOR_PROMPT` → 24/24.
- **DeepEval not installed:** needs `click<8.4`, Hugging Face hub 2.x needs `click>=8.4.2` (explained in `11_evaluation_safety.md`).
- **CrewAI** uses its own LLM class; Groq works through CrewAI's OpenAI connector with Groq's base URL.
- **SQL safety test found a real gap:** a test that switches off the keyword check showed that on SQLite a
  `WITH … INSERT` was NOT undone by rollback (Python's sqlite3 driver doesn't open a transaction for it). Fix:
  `PRAGMA query_only = ON` during agent queries. Good "why I write tests for security layers" story.
- **CI was red from the first push:** plain `pytest` couldn't import `app` (`python -m pytest` hid it) →
  `pythonpath = ["."]` in `pyproject.toml`.
- **Mac support:** checked every pinned package for macOS wheels with `uv pip install --dry-run --python-platform`;
  torch 2.16 needs macOS 14+ Apple Silicon, faiss-cpu pinned to 1.15.1 for macOS 14. Hidden `.DS_Store` files are skipped.
- Harmless: some Hugging Face "Loading weights" lines can appear when running lessons.

## 5. Starting a session
1. Read `CLAUDE.md`, this file, then `learning/README.md`.
2. New device / first time? → section 0 above, step by step.
3. Ask which phase the learner is on. If new: `learning/HOW_IT_WORKS.md`, then "Day 0" in `learning/README.md`.
4. Before a new phase, ask 2–3 quick recap questions on the previous one.
5. When they run a script, ask them to paste the output and explain each part.
6. If a lesson or doc is wrong, fix it, run `ruff check .` and `pytest`, and push only if they pass.

## 6. About the learner (keep these rules)
- **Zero budget:** free tools only, never anything that needs a credit card.
- **Very simple language**, analogies, no overcomplication; click-by-click steps whenever they must act.
- Uses a **Mac** (Apple Silicon, zsh, VS Code). Give Mac commands.
- Keep the repo clean and organised; product code must keep working on a fresh clone.
- Privacy: never put their email or keys in files, commits or outside requests.
- Be honest in interview prep: say what is a demo (9 sample docs, one demo user, SQLite memory) and how it
  would scale (`learning/docs/14_interview_prep.md`).
- When they say "flush learning mode": follow the steps in `CLAUDE.md`, run the tests, push.
