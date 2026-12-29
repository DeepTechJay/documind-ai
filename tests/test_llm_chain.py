"""The model fallback chain: right order, providers without a key are skipped. (No real LLM calls.)"""

import pytest

from app.config import settings
from app.llm import model_chain


def names(chain) -> list[str]:
    return [getattr(m, "model_name", None) or getattr(m, "model", "") for m in chain]


@pytest.fixture
def keys(monkeypatch):
    """Set fake keys / provider for one test (constructing a model makes no network call)."""
    def set_keys(groq: str, google: str, provider: str = "groq"):
        monkeypatch.setattr(settings, "groq_api_key", groq)
        monkeypatch.setattr(settings, "google_api_key", google)
        monkeypatch.setattr(settings, "llm_provider", provider)
    return set_keys


def test_groq_first_then_gemini(keys):
    keys("fake-groq", "fake-google")
    chain = names(model_chain())
    assert len(chain) == 5
    assert chain[0] == settings.groq_model and settings.gemini_model in chain[3]


def test_gemini_provider_puts_gemini_first(keys):
    keys("fake-groq", "fake-google", provider="gemini")
    chain = names(model_chain())
    assert settings.gemini_model in chain[0] and chain[-1] == "openai/gpt-oss-20b"


def test_provider_without_key_is_skipped(keys):
    keys("", "fake-google")
    assert all("gemini" in n for n in names(model_chain()))


def test_no_key_at_all_gives_a_clear_error(keys):
    keys("", "")
    with pytest.raises(RuntimeError, match="No LLM API key"):
        model_chain()
