"""
check_setup.py — "Is my computer ready?" checker.

Run it from the project folder:
    python -m scripts.check_setup

It checks, one by one:
    1. Python version
    2. The .env file exists
    3. Each API key is filled in  (Groq or Google is required; LangSmith and Hugging Face are optional)
    4. LangSmith key works        (checked first, so its errors don't mix with others)
    5. Every Groq model in .env really answers   (main + backups)
    6. Every Gemini model in .env really answers (main + backups)
    7. Hugging Face token works
    8. The database works (SQLite file, or PostgreSQL if you set DATABASE_URL)
    9. Docker is running (optional: only for PostgreSQL / docker compose)

Run this every time you set up the project on a NEW computer.
"""

import os
import shutil
import subprocess
import sys

import httpx  # a small library for calling websites

from app.config import ENV_FILE, settings
from app.llm import get_llm, split_names

# Make sure emojis print correctly on Windows terminals.
sys.stdout.reconfigure(encoding="utf-8")

passed = 0
failed = 0


def ok(msg: str) -> None:
    global passed
    passed += 1
    print(f"  ✅ {msg}")


def fail(msg: str, fix: str) -> None:
    global failed
    failed += 1
    print(f"  ❌ {msg}")
    print(f"     👉 Fix: {fix}")


def short(error: Exception) -> str:
    """Keep error messages to one short line."""
    return str(error).splitlines()[0][:150]


def warn(msg: str) -> None:
    print(f"  ⚠️  {msg}")


def test_llm(provider: str, model: str) -> str:
    """Ask an LLM to say OK."""
    return get_llm(provider, model=model).invoke("Reply with just the word: OK").text.strip()


# ---------------------------------------------------------------
print("\n1) Python version")
if sys.version_info >= (3, 11):
    ok(f"Python {sys.version.split()[0]}")
else:
    fail(f"Python {sys.version.split()[0]} is too old", "Install Python 3.12 from python.org")

# ---------------------------------------------------------------
print("\n2) .env file")
if ENV_FILE.exists():
    ok(".env found")
else:
    fail(".env not found", "Copy .env.example, rename the copy to .env, and paste your keys in it")

# ---------------------------------------------------------------
print("\n3) API keys filled in")
llm_keys = {"GROQ_API_KEY": settings.groq_api_key, "GOOGLE_API_KEY": settings.google_api_key}
optional_keys = {"LANGSMITH_API_KEY": settings.langsmith_api_key, "HF_TOKEN": settings.hf_token}
for name, value in llm_keys.items():
    if value:
        ok(f"{name} is set")
    else:
        warn(f"{name} is empty -> its models are skipped (the app uses the other provider)")
if not any(llm_keys.values()):
    fail("No LLM key at all", "Paste at least GROQ_API_KEY (best: both Groq and Google) into the .env file")
for name, value in optional_keys.items():
    if value:
        ok(f"{name} is set")
    else:
        warn(f"{name} is empty (optional: the app works without it)")

# ---------------------------------------------------------------
print("\n4) LangSmith key works?")
langsmith_ok = False
if settings.langsmith_api_key:
    try:
        from langsmith import Client

        next(iter(Client().list_projects(limit=1)), None)
        langsmith_ok = True
        ok(f"LangSmith connected (traces go to project '{settings.langsmith_project}')")
    except Exception as e:
        fail(
            f"LangSmith failed: {short(e)}",
            "Create a NEW key at smith.langchain.com > Settings > API Keys, "
            "copy the WHOLE key, and paste it after LANGSMITH_API_KEY= in .env",
        )
else:
    print("  ⏭️  Skipped (no key)")

# If LangSmith doesn't work, switch tracing OFF for the rest of this check,
# so its error messages don't fill the screen.
if not langsmith_ok:
    os.environ["LANGSMITH_TRACING"] = "false"

# ---------------------------------------------------------------
print("\n5) Groq models answer? (main + backups)")
if settings.groq_api_key:
    for model in [settings.groq_model, *split_names(settings.groq_fallback_models)]:
        try:
            ok(f"Groq {model} said: {test_llm('groq', model)}")
        except Exception as e:
            fail(
                f"Groq {model} failed: {short(e)}",
                "401 = wrong key (create a new one). 429 = daily limit, try tomorrow. If the model no longer "
                "exists, pick one from https://console.groq.com/docs/models and change it in .env",
            )
else:
    print("  ⏭️  Skipped (no key)")

# ---------------------------------------------------------------
print("\n6) Gemini models answer? (main + backups)")
if settings.google_api_key:
    for model in [settings.gemini_model, *split_names(settings.gemini_fallback_models)]:
        try:
            ok(f"Gemini {model} said: {test_llm('gemini', model)}")
        except Exception as e:
            fail(
                f"Gemini {model} failed: {short(e)}",
                "503/504 = Google is busy, just try again later. If the model no longer exists, pick a free "
                "'flash-lite' model from https://ai.google.dev/gemini-api/docs/models and change it in .env",
            )
else:
    print("  ⏭️  Skipped (no key)")

# ---------------------------------------------------------------
print("\n7) Hugging Face token works?")
if settings.hf_token:
    try:
        r = httpx.get(
            "https://huggingface.co/api/whoami-v2",
            headers={"Authorization": f"Bearer {settings.hf_token}"},
            timeout=15,
        )
        r.raise_for_status()
        ok("Hugging Face token is valid")
    except Exception as e:
        fail(f"Hugging Face failed: {short(e)}", "Create a new 'Read' token at huggingface.co/settings/tokens")
else:
    print("  ⏭️  Skipped (no key)")

# ---------------------------------------------------------------
print("\n8) Database works?")
try:
    from sqlalchemy import text

    from app.database import SessionLocal, init_db

    init_db()  # creates the tables if they don't exist yet
    with SessionLocal() as db:
        count = db.execute(text("SELECT COUNT(*) FROM documents")).scalar()
    kind = "PostgreSQL" if settings.database_url.startswith("postgresql") else "SQLite"
    ok(f"{kind} database works ({count} documents stored)")
    if count == 0:
        print("     💡 Tip: load the 9 sample documents with:  python -m scripts.load_samples")
except Exception as e:
    fail(f"Database failed: {short(e)}",
         "Using PostgreSQL? Start it with 'docker compose up -d db'. "
         "Or put a # in front of DATABASE_URL in .env to use the simple SQLite file.")

# ---------------------------------------------------------------
print("\n9) Docker running? (optional)")
if shutil.which("docker") is None:
    print("  ⚠️  Docker not installed. Optional: only needed for PostgreSQL / 'docker compose'.")
else:
    try:
        running = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=30).returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        running = False
    if running:
        ok("Docker is running")
    else:
        print("  ⚠️  Docker is installed but not running. Optional: open Docker Desktop if you want "
              "PostgreSQL or 'docker compose'.")

# ---------------------------------------------------------------
print("\n" + "-" * 50)
if failed == 0:
    print(f"🎉 All {passed} checks passed. You're ready!")
else:
    print(f"Result: {passed} passed, {failed} failed. Fix the ❌ items above and run again.")
