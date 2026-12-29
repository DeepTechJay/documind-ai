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
├── learning/            → lessons, docs and the tutor guide (removed after studying)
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

**What you need:** a Mac with Apple Silicon (M1 or newer) and macOS 14+. Check: Apple menu  → **About This Mac** →
"Chip: Apple M…" and "macOS 14" or higher. *(An **Intel** Mac can't install PyTorch 2.16 → use Docker: README → Option A.)*

### Step A — Install the tools (once per computer)
1. **Python 3.12:** open **python.org/downloads/macos** → under "Python 3.12.x" click **Download macOS 64-bit universal2 installer** →
   open the downloaded `.pkg` → **Continue** → **Agree** → **Install** → enter your Mac password → **Close**.
2. **Git:** open **Terminal** (⌘ Space → type `Terminal` → Enter) → type `git --version` → Enter.
   If a window asks to install "command line developer tools" → click **Install** → wait → run `git --version` again.
3. **VS Code:** **code.visualstudio.com** → **Download for Mac** → open the zip → drag **Visual Studio Code** into **Applications**.
4. *(Optional)* **Docker Desktop:** **docker.com/products/docker-desktop** → **Download for Mac – Apple Silicon** → drag to Applications → open it once.

### Step B — Get the code and install the packages
In Terminal:
```bash
cd ~                                   # your home folder
git clone https://github.com/DeepTechJay/documind-ai.git
cd documind-ai
python3.12 -m venv .venv               # create the private toolbox
source .venv/bin/activate              # switch it on -> the line now starts with (.venv)
pip install --upgrade pip
pip install -r learning/requirements.txt   # app + tests + lesson extras, 5-15 min
cp .env.example .env                   # your own copy of the settings file
code .                                 # open the folder in VS Code (if "code" is unknown: VS Code → File → Open Folder → documind-ai)
```
*(In VS Code, if `code` doesn't work in Terminal: press ⇧⌘P → type "shell command" → **Install 'code' command in PATH**.)*

### Step C — Get your free API keys (no credit card anywhere)
Open `.env` in VS Code (left sidebar → click `.env`). For each key below: create it, **copy** it, and paste it
**right after the `=`** on its line, with no spaces and no quotes. Example: `GROQ_API_KEY=gsk_abc123...`
Save with **⌘S**. *(Finder hides files starting with a dot; VS Code shows them. That's normal.)*

**1. Groq: the main AI brain (required)**
1. Go to **console.groq.com** → **Log in** (Google, GitHub or email).
2. In the left menu click **API Keys** → **Create API Key**.
3. Name: `documind` → **Submit**.
4. Click **Copy**. ⚠️ The key is shown **only once**. If you lose it, delete it and create a new one.
5. In `.env`, paste it after **`GROQ_API_KEY=`** (line starts with `gsk_`).

**2. Google Gemini: the backup brain (strongly recommended)**
1. Go to **aistudio.google.com/apikey** → sign in with a Google account → accept the terms if asked.
2. Click **Create API key** → pick **Create API key in new project** (or choose an existing project).
3. Click the **copy** icon next to the new key.
4. In `.env`, paste it after **`GOOGLE_API_KEY=`** (it starts with `AIza`).
   *Free tier: no billing account needed. Don't click "Set up billing".*

**3. LangSmith: tracing dashboard (optional, very nice for interviews)**
1. Go to **smith.langchain.com** → **Sign up** (choose the free **Developer** plan).
2. Click the **⚙️ Settings** gear (bottom-left) → **API Keys** → **Create API Key**.
3. Description: `documind`, type **Personal Access Token** → **Create API Key** → **Copy** (shown only once).
4. In `.env`, paste it after **`LANGSMITH_API_KEY=`** (starts with `lsv2_`).
5. ⚠️ **Look at your browser's address bar** and set `LANGSMITH_ENDPOINT` to match it:

   | Address bar starts with | Put in `.env` |
   |---|---|
   | `smith.langchain.com` | `LANGSMITH_ENDPOINT=https://api.smith.langchain.com` |
   | `eu.smith.langchain.com` | `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com` |
   | `aws.smith.langchain.com` | `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com` |

   Wrong match = `403 Forbidden` even with a correct key. No key at all = tracing simply switches off.

**4. Hugging Face: token for model downloads (optional)**
1. Go to **huggingface.co** → **Sign Up** (or log in).
2. Click your **profile picture** (top-right) → **Settings** → **Access Tokens** (or open **huggingface.co/settings/tokens**).
3. **+ Create new token** → Token type **Read** → name `documind` → **Create token** → **Copy**.
4. In `.env`, paste it after **`HF_TOKEN=`** (starts with `hf_`).

Leave every other line in `.env` as it is: the defaults already work.

### Step D — Check everything
```bash
python -m scripts.check_setup          # every line should be ✅ (⚠️ only for optional things)
python -m scripts.load_samples         # load the 9 sample documents
python -m scripts.load_samples --approve
```
Then start the app (two terminals, venv on in both: `source .venv/bin/activate`):
`uvicorn app.api.main:app --reload` and `streamlit run ui/app.py` → **http://localhost:8501** (admin / documind123).

**On Windows (PowerShell):** same steps, but `python -m venv .venv`, `.\.venv\Scripts\Activate.ps1` and `copy .env.example .env`.

Your keys are **not** on GitHub (that's the point). Keep them in a password manager, or just create new free keys.

---

## 4. 🎤 Interview questions

1. **Why use a virtual environment?** → So each project has its own package versions and they don't clash.
2. **How do you handle API keys?** → In a `.env` file loaded as environment variables. The file is in `.gitignore`, and I commit only a `.env.example` template.
3. **Why pin versions in requirements.txt?** → So the app installs exactly the same way on every machine, with no surprise breakage.
4. **What does `.gitignore` do?** → Tells Git which files never to track, like secrets, virtual environments and cache files.
5. **What is LangSmith tracing?** → It automatically records every LLM call (input, output, time, tokens), so you can debug and monitor the app.
