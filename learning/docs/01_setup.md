# Phase 0 — Setup: preparing the workshop 🧰

> **Goal:** get a clean, safe project folder that works the same on **any** computer.
> Like setting up a kitchen before cooking: clean counter, labelled jars, the gas tested.

---

## 1. What we created, and why

```
documind-ai/
├── app/
│   ├── __init__.py      → tells Python "this folder is a package (a box of code)"
│   └── config.py        → reads your secret keys from .env, in ONE place
├── scripts/
│   └── check_setup.py   → checks that your computer is ready
├── docs/                → these lessons
├── .env.example         → template for your secret keys (safe to share, no real keys)
├── .env                 → YOUR real keys (secret, never uploaded)
├── .gitignore           → list of files Git must never upload
├── requirements.txt     → exact list of Python packages
├── README.md            → front page of the project on GitHub
└── CLAUDE.md            → instructions so any Claude session teaches you the same way
```

---

## 2. The concepts, simply

### 🏠 Virtual environment (`.venv`)
- **What:** A private box of Python packages, just for this project.
- **Analogy:** Each project gets its own **toolbox**. Project A needs a hammer v1, project B needs hammer v2. Separate boxes = no fights.
- **Command:** `python3.12 -m venv .venv` creates it. `source .venv/bin/activate` switches it on
  (Windows: `.\.venv\Scripts\Activate.ps1`). Once it's on, plain `python` means the venv's Python.
- **How you know it's on:** your terminal line starts with `(.venv)`.
- **Not uploaded to GitHub** — it's big, and it can be rebuilt anytime from `requirements.txt`.

### 📋 `requirements.txt`
- **What:** A shopping list of packages, with **exact versions** (`langchain==1.7.1`).
- **Analogy:** A recipe that says "200 g sugar", not "some sugar". Same recipe → same cake on every device.
- **Command:** `pip install -r requirements.txt` installs everything on the list.
- We have **two** lists: `requirements.txt` = what the app needs (used by Docker), and
  `requirements-dev.txt` = that **plus** test tools, and `learning/requirements.txt` = all of that **plus** the lesson extras
  (Ragas, CrewAI, FAISS, charts). For studying, install the learning one.

### 🔐 `.env` and `.env.example`
- **What:** `.env` holds your secret API keys. `.env.example` is the same file with **empty** values.
- **Analogy:** `.env` is your house key 🔑. `.env.example` is a drawing showing *where* the key goes. You share the drawing, never the key.
- **Why:** if your key reaches GitHub, anyone can use your account. Bots scan GitHub for leaked keys within minutes.

### 🙈 `.gitignore`
- **What:** A list of files Git pretends don't exist.
- **We ignore:** `.env` (secrets), `.venv/` (rebuildable), `__pycache__/` (Python's junk files).

### ⚙️ `app/config.py` — one place for settings
- **What:** Reads `.env` once. Every other file just writes `from app.config import settings`.
- **Analogy:** A single **notice board** in the office instead of sticky notes everywhere.
- **Pydantic Settings:** checks types for you. `LANGSMITH_TRACING=true` (text) becomes `True` (a real yes/no value).
- **Interview point:** "I never hard-code secrets; I load them from environment variables." ✅

### ✅ `scripts/check_setup.py`
- **What:** Tests each piece: Python version, keys, Groq, Gemini, LangSmith, Hugging Face, Docker.
- **Why:** on a new computer, one command tells you exactly what's missing, and how to fix it.
- **Run:** `python -m scripts.check_setup`
  - `-m` means "run this as a module, from the project root". That way `from app.config import ...` works.

### 🌳 Git & GitHub
- **Git:** saves snapshots ("commits") of your code on your computer. Like **save points** in a game.
- **GitHub:** a website that stores those snapshots online. Your backup + portfolio.
- **The 3 commands you'll use most:**
  ```bash
  git add .                     # pick ALL changed files for the next snapshot
  git commit -m "message"       # take the snapshot, with a note
  git push                      # upload snapshots to GitHub
  ```

### 🔍 LangSmith tracing (switched on by `.env`)
- With `LANGSMITH_TRACING=true`, **every LLM call is recorded automatically** on smith.langchain.com.
- You didn't write any tracing code. LangChain sees the setting and does it for you.
- Open LangSmith → Tracing → project **documind** → you'll see the "Reply with OK" calls from the checker.
- ⚠️ **Server region:** LangSmith has several servers. Your account lives on the one in your browser's address bar
  (ours: `aws.smith.langchain.com`). The code must talk to the **matching API address** (`LANGSMITH_ENDPOINT` in `.env`).
  Wrong server = `403 Forbidden`, even with a correct key. *(We hit exactly this bug in Phase 0!)*

---

## 3. Moving to a new computer (the full recipe)

**On a Mac** (Apple Silicon M1 or newer, macOS 14+):
1. Install Python 3.12: go to **python.org/downloads/macos** → download the latest **Python 3.12.x macOS installer** → open it → **Continue** → **Install**.
   (Or, if you use Homebrew: `brew install python@3.12`.) Git: run `git --version` in Terminal; if it's missing, macOS offers to install it → click **Install**.
2. In Terminal (or VS Code → Terminal → New Terminal):
```bash
git clone https://github.com/DeepTechJay/documind-ai.git
cd documind-ai
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r learning/requirements.txt   # everything (app + tests + lesson extras), 5-15 min
cp .env.example .env          # then open .env and paste your keys
python -m scripts.check_setup
```
**On Windows (PowerShell):** same steps, but `python -m venv .venv`, `.\.venv\Scripts\Activate.ps1` and `copy .env.example .env`.

> An **Intel** Mac can't install PyTorch 2.16 (no Intel Mac build). Use Docker there: README → Option A.
Your keys are **not** on GitHub (that's the point), so keep them somewhere safe, like a password manager.
You can also just create new free keys on the new device.

---

## 4. 🎤 Interview questions

1. **Why use a virtual environment?** → So each project has its own package versions and they don't clash.
2. **How do you handle API keys?** → In a `.env` file loaded as environment variables. The file is in `.gitignore`, and I commit only a `.env.example` template.
3. **Why pin versions in requirements.txt?** → So the app installs exactly the same way on every machine, with no surprise breakage.
4. **What does `.gitignore` do?** → Tells Git which files never to track, like secrets, virtual environments and cache files.
5. **What is LangSmith tracing?** → It automatically records every LLM call (input, output, time, tokens), so you can debug and monitor the app.
