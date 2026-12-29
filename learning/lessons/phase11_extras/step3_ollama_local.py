"""
STEP 3 — Ollama: run an LLM on YOUR OWN laptop (no internet, no API key, no limits).

Run:   python -m learning.lessons.phase11_extras.step3_ollama_local
Needs (optional, free): the Ollama app + a small model. Steps are printed if it's missing.

Simple idea:
    Groq/Gemini = renting a big brain in someone else's data centre (fast, but rate limits).
    Ollama      = a small brain living on your own computer (private, offline, slower, less smart).

    Companies use local models when documents are secret and must never leave the building.
"""

import time

import httpx

from app.config import settings
from app.llm import get_llm

# 1. Is the Ollama app running? (it listens on http://localhost:11434)
try:
    models = [m["name"] for m in httpx.get("http://localhost:11434/api/tags", timeout=3).json()["models"]]
except httpx.HTTPError:
    print("❌ Ollama is not running. It's optional. To try it (free):")
    print("   1. Download and install it from https://ollama.com/download (Download for macOS).")
    print(f"   2. In Terminal run:   ollama pull {settings.ollama_model}     (~2 GB download)")
    print("   3. Run this script again.")
    raise SystemExit(0)

if not any(m.startswith(settings.ollama_model) for m in models):
    print(f"❌ Model '{settings.ollama_model}' not downloaded. Run:  ollama pull {settings.ollama_model}")
    print(f"   Models you have: {models or 'none'}")
    raise SystemExit(0)

# 2. Same get_llm(), different provider. The rest of the code would not change at all.
question = "In one sentence: what is an invoice?"
for provider in ["ollama", "groq"]:
    start = time.time()
    answer = get_llm(provider).invoke(question).text
    print(f"\n[{provider}] ({time.time() - start:.1f}s)\n{answer}")

# 👉 Want the WHOLE DocuMind app on Ollama? Set LLM_PROVIDER=ollama in .env.
#    (Small local models are weaker at tool calling, so agents may make more mistakes.)
