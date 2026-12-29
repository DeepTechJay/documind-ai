"""
llm.py — ONE place where DocuMind gets its LLMs.

    from app.llm import get_llm, resilient, main_model, fallback_models

    llm = get_llm()                          # the main model (provider from .env, default Groq)
    llm = get_llm("gemini")                  # Google Gemini (free tier)
    llm = get_llm("ollama")                  # a model running on YOUR laptop (optional)
    llm = get_llm(temperature=0.9)           # more creative answers
    llm = get_llm(model="qwen/qwen3.8-27b")  # a different model from the same provider

    llm = resilient()                        # main model + automatic BACKUP models
    llm = main_model()                       # the first usable model (skips providers with no key)
    llm = resilient(lambda m: m.with_structured_output(MyForm))

Why backups (fallbacks)?
    Free tiers have limits. Groq allows ~100 requests per day PER MODEL. When the main model
    hits its limit (error 429) or is busy, `resilient()` automatically tries the next model:
        gpt-oss-120b -> qwen3.8-27b -> gpt-oss-20b -> Gemini 3.5 flash-lite -> Gemini 3.1 flash-lite
    (model names come from .env). A provider with no API key is skipped.
    Real production apps do the same, to survive outages and rate limits.
"""

from collections.abc import Callable

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable

from app.config import settings


def get_llm(
    provider: str | None = None,
    temperature: float = 0,
    model: str | None = None,
) -> BaseChatModel:
    """
    provider:    "groq", "gemini" or "ollama"  (empty = LLM_PROVIDER from .env)
    temperature: 0 = same, focused answers  |  higher = more creative, varied answers
    model:       optional. Leave empty to use the model from .env
    """
    provider = provider or settings.llm_provider

    if provider == "groq":
        name = f"groq:{model or settings.groq_model}"
        extra = {"api_key": settings.groq_api_key, "temperature": temperature}
    elif provider == "gemini":
        name = f"google_genai:{model or settings.gemini_model}"
        # Newer Gemini models use fixed creativity settings and ignore temperature,
        # so we don't send it. Free Gemini is sometimes "busy" (error 503) for a few seconds,
        # so it may retry 3 times (waiting a bit longer each time) before giving up.
        extra = {"api_key": settings.google_api_key, "max_retries": 3}
    elif provider == "ollama":
        # Runs locally: no API key, no internet, no limits. Needs the Ollama app installed.
        # (No timeout/retries: there is no rate limit, and a slow laptop may need a while.)
        return init_chat_model(f"ollama:{model or settings.ollama_model}", temperature=temperature)
    else:
        raise ValueError(f"Unknown provider '{provider}'. Use 'groq', 'gemini' or 'ollama'.")

    # init_chat_model = LangChain's "universal adapter".
    # The text before ':' picks the provider, the rest is the model name.
    # Paid providers work EXACTLY the same way (we don't use them, they cost money):
    #     init_chat_model("openai:gpt-4o-mini")
    #     init_chat_model("anthropic:claude-sonnet-5-5")
    extra.setdefault("max_retries", 1)  # retry once if the call fails (then the backup model takes over)
    return init_chat_model(
        name,
        timeout=60,      # give up after 60 seconds instead of waiting forever
        **extra,
    )


def split_names(text: str) -> list[str]:
    """'a, b' -> ['a', 'b']"""
    return [name.strip() for name in text.split(",") if name.strip()]


def model_chain(temperature: float = 0) -> list[BaseChatModel]:
    """
    Every usable model, best first: the main provider's models, then the other free provider's.
    A provider WITHOUT an API key in .env is skipped (calling it would only fail and waste time).
        LLM_PROVIDER=groq   -> 3 Groq models, then 2 Gemini models
        LLM_PROVIDER=gemini -> 2 Gemini models, then 3 Groq models
    """
    if settings.llm_provider == "ollama":
        return [get_llm("ollama", temperature)]  # local model: no limits, no backups needed

    groq, gemini = [], []
    if settings.groq_api_key:
        groq = [get_llm("groq", temperature, m)
                for m in [settings.groq_model, *split_names(settings.groq_fallback_models)]]
    if settings.google_api_key:
        gemini = [get_llm("gemini", temperature, m)
                  for m in [settings.gemini_model, *split_names(settings.gemini_fallback_models)]]

    chain = gemini + groq if settings.llm_provider == "gemini" else groq + gemini
    if not chain:
        raise RuntimeError("No LLM API key found. Paste GROQ_API_KEY and/or GOOGLE_API_KEY into the .env file "
                           "(see README -> Quick start), then restart.")
    return chain


def main_model(temperature: float = 0) -> BaseChatModel:
    """The first model of the chain (the one that is tried first)."""
    return model_chain(temperature)[0]


def fallback_models(temperature: float = 0) -> list[BaseChatModel]:
    """The backup models, in the order they are tried (used by the agents' ModelFallbackMiddleware)."""
    return model_chain(temperature)[1:]


def resilient(build: Callable[[BaseChatModel], Runnable] = lambda m: m, temperature: float = 0) -> Runnable:
    """
    Main model + backups. `build` is applied to EVERY model, e.g.
        resilient(lambda m: m.with_structured_output(InvoiceData))
    gives a structured-output model that falls back to structured-output backups.
    """
    main, *backups = [build(m) for m in model_chain(temperature)]
    return main.with_fallbacks(backups) if backups else main
