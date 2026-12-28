"""
config.py — ONE place for all settings.

Simple idea:
    Your secrets (API keys) live in the .env file.
    This file reads .env once, and the rest of the app just does:

        from app.config import settings
        settings.groq_api_key
"""

from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# The project's root folder (the folder that holds .env), found from this file's location.
# This works on any computer, no matter where you cloned the repo.
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"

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

    # Groq — our main free LLM
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    # Google Gemini — our second free LLM
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # LangSmith — tracing dashboard
    langsmith_api_key: str = ""
    langsmith_tracing: bool = False
    langsmith_project: str = "documind"
    langsmith_endpoint: str = "https://api.smith.langchain.com"  # server address (depends on your account region)

    # Hugging Face — free models
    hf_token: str = ""


# Create the settings ONCE. Every other file imports this same object.
settings = Settings()
