from __future__ import annotations

from support_agent.llm.base import LLMClient, LLMError


def create_llm(provider: str, model: str | None = None) -> LLMClient:
    provider = provider.lower()
    if provider == "offline":
        from support_agent.llm.offline import OfflineLLM

        return OfflineLLM()
    if provider == "anthropic":
        from support_agent.llm.anthropic_client import AnthropicClient

        return AnthropicClient(model=model)
    if provider in ("openai", "gemini"):
        from support_agent.llm.openai_client import OpenAICompatibleClient

        return OpenAICompatibleClient(provider, model=model)
    raise LLMError(f"Unknown LLM_PROVIDER {provider!r}. Use offline, anthropic, openai or gemini.")
