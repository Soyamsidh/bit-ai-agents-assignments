"""Client for OpenAI-compatible Chat Completions APIs (OpenAI, Gemini, others)."""

from __future__ import annotations

import json
import os
from typing import Any

from support_agent.llm.base import LLMError, post_json
from support_agent.messages import LLMResponse, ToolCall

PROVIDERS = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", "gpt-4.1-mini"),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "GEMINI_API_KEY",
        "gemini-2.5-flash",
    ),
}


class OpenAICompatibleClient:
    def __init__(self, provider: str = "openai", model: str | None = None) -> None:
        if provider not in PROVIDERS:
            raise LLMError(f"Unknown OpenAI-compatible provider: {provider}")
        default_url, key_env, default_model = PROVIDERS[provider]
        self.base_url = os.getenv("LLM_BASE_URL", default_url).rstrip("/")
        self.api_key = os.getenv(key_env, "")
        if not self.api_key:
            raise LLMError(f"Set {key_env} to use the {provider} provider.")
        self.model = model or default_model

    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *to_openai_messages(messages)],
        }
        if tools:
            payload["tools"] = [
                {"type": "function", "function": {
                    "name": t["name"], "description": t["description"],
                    "parameters": t["parameters"]}}
                for t in tools
            ]
        data = post_json(
            f"{self.base_url}/chat/completions",
            payload,
            headers={"authorization": f"Bearer {self.api_key}"},
        )
        try:
            choice = data["choices"][0]
            message = choice["message"]
        except (KeyError, IndexError) as exc:
            raise LLMError(f"Unexpected response shape: {str(data)[:300]}") from exc
        calls = []
        for raw in message.get("tool_calls") or []:
            arguments = raw["function"].get("arguments") or "{}"
            try:
                parsed = json.loads(arguments)
            except json.JSONDecodeError:
                parsed = {"_raw": arguments}
            calls.append(ToolCall(raw["id"], raw["function"]["name"], parsed))
        return LLMResponse(
            text=message.get("content"),
            tool_calls=calls,
            stop_reason=choice.get("finish_reason", "stop"),
            usage=data.get("usage", {}),
        )


def to_openai_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    converted: list[dict[str, Any]] = []
    for message in messages:
        if message["role"] == "assistant" and message.get("tool_calls"):
            converted.append({
                "role": "assistant",
                "content": message.get("content"),
                "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                    for c in message["tool_calls"]
                ],
            })
        elif message["role"] == "tool":
            converted.append({
                "role": "tool",
                "tool_call_id": message["tool_call_id"],
                "content": message["content"],
            })
        else:
            converted.append({"role": message["role"], "content": message.get("content") or ""})
    return converted
