"""LLM providers behind one interface. `get_llm` builds the configured provider."""

from app.core.config import Settings
from app.llm.base import LLM, LLMError, ask_json


def get_llm(settings: Settings, model: str | None = None) -> LLM:
    """The configured provider with `model` (default LLM_MODEL)."""
    name = model or settings.llm_model
    if settings.llm_provider == "anthropic":
        from app.llm.anthropic import AnthropicLLM

        return AnthropicLLM(
            name, settings.anthropic_api_key.get_secret_value(), settings.llm_effort
        )
    from app.llm.ollama import OllamaLLM

    return OllamaLLM(name, settings.ollama_base_url)


__all__ = ["LLM", "LLMError", "ask_json", "get_llm"]
