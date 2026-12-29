"""
config.py — ONE place for all settings.

Simple idea:
    Your secrets (API keys) and settings live in the .env file.
    This file reads .env once, and the rest of the app just does:

        from app.config import settings
        settings.groq_api_key
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Hide noisy (harmless) messages from the Hugging Face libraries.
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("TQDM_DISABLE", "1")  # no progress bars when loading models

# The project's root folder, found from this file's location.
# This works on any computer, no matter where you cloned the repo.
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"

# Folders
DATA_DIR = ROOT_DIR / "data"          # sample data that IS in Git
STORAGE_DIR = ROOT_DIR / "storage"    # things the app creates while running (NOT in Git)
UPLOAD_DIR = STORAGE_DIR / "uploads"  # uploaded files
STORAGE_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

# Copy everything from .env into the "environment".
# Why? Some libraries (like LangSmith) look for their keys there automatically.
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    """
    Each line below = one setting.
    Pydantic fills it from the environment variable with the same name
    (in capitals: groq_api_key  <-  GROQ_API_KEY).
    The value after '=' is the default, used if .env doesn't have it.
    """

    # --- LLMs ---
    llm_provider: str = "groq"  # main provider: groq | gemini | ollama
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    # Backup Groq models (each has its OWN daily limit), tried in order, then Gemini.
    groq_fallback_models: str = "qwen/qwen3.8-27b,openai/gpt-oss-20b"
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    # Backup Gemini models, tried after the main Gemini model (each has its own free limit).
    gemini_fallback_models: str = "gemini-3.1-flash-lite"
    ollama_model: str = "qwen2.5:3b"  # only if you install Ollama (optional)
    prompt_guard_model: str = "meta-llama/llama-prompt-guard-2-86m"  # attack detector on Groq (guardrails.py)

    # --- LangSmith (tracing) ---
    langsmith_api_key: str = ""
    langsmith_tracing: bool = False
    langsmith_project: str = "documind"
    langsmith_endpoint: str = "https://api.smith.langchain.com"

    # --- Hugging Face (free local models) ---
    hf_token: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"  # text -> numbers
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"     # re-sorts search results

    # --- Database ---
    # Default = SQLite (a single file, zero setup). The .env uses PostgreSQL in Docker.
    database_url: str = f"sqlite:///{(STORAGE_DIR / 'documind.db').as_posix()}"

    # --- Business rules ---
    approval_threshold: float = 100_000  # invoices above this amount (INR) need human approval

    # --- API security ---
    jwt_secret: str = "change-me-in-production"
    demo_username: str = "admin"
    demo_password: str = "documind123"

    # --- Where the web UI finds the API ---
    api_url: str = "http://localhost:8000"


# Create the settings ONCE. Every other file imports this same object.
settings = Settings()

# Tracing switched on but no LangSmith key yet? Switch it off, instead of printing an error on every LLM call.
if settings.langsmith_tracing and not settings.langsmith_api_key:
    settings.langsmith_tracing = False
    os.environ["LANGSMITH_TRACING"] = "false"
