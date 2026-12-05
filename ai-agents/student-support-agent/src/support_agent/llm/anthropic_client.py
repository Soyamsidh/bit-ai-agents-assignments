"""Anthropic Messages API client written directly against the REST endpoint."""

from __future__ import annotations

import json
import os
from typing import Any

from support_agent.llm.base import LLMError, post_json
from support_agent.messages import LLMResponse, ToolCall

API_URL = "https://api.anthropic.com/v1/messages"


class AnthropicClient:
    def __init__(self, model: str | None = None, max_tokens: int = 1024) -> None:
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "")
        if not self.api_key:
            raise LLMError("Set ANTHROPIC_API_KEY to use the Anthropic provider.")
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
        self.max_tokens = max_tokens

    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": to_anthropic_messages(messages),
        }
        if tools:
            payload["tools"] = [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "input_schema": t["parameters"],
                }
                for t in tools
            ]
        data = post_json(
            API_URL,
            payload,
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
        )
        texts: list[str] = []
        calls: list[ToolCall] = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                texts.append(block["text"])
            elif block.get("type") == "tool_use":
                calls.append(ToolCall(block["id"], block["name"], block.get("input") or {}))
        return LLMResponse(
            text="\n".join(texts) or None,
            tool_calls=calls,
            stop_reason=data.get("stop_reason", "end_turn"),
            usage=data.get("usage", {}),
        )


def to_anthropic_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert neutral history to Anthropic content blocks.

    Consecutive tool results are grouped into a single user message, because the
    API expects every tool_use block to be answered in the next user turn.
    """
    converted: list[dict[str, Any]] = []
    for message in messages:
        role = message["role"]
        if role == "user":
            converted.append({"role": "user", "content": message["content"]})
        elif role == "assistant":
            blocks: list[dict[str, Any]] = []
            if message.get("content"):
                blocks.append({"type": "text", "text": message["content"]})
            for call in message.get("tool_calls", []):
                blocks.append(
                    {"type": "tool_use", "id": call["id"], "name": call["name"],
                     "input": call.get("arguments", {})}
                )
            converted.append({"role": "assistant", "content": blocks or ""})
        elif role == "tool":
            block = {
                "type": "tool_result",
                "tool_use_id": message["tool_call_id"],
                "content": message["content"],
            }
            previous = converted[-1] if converted else None
            if (
                previous
                and previous["role"] == "user"
                and isinstance(previous["content"], list)
                and all(b.get("type") == "tool_result" for b in previous["content"])
            ):
                previous["content"].append(block)
            else:
                converted.append({"role": "user", "content": [block]})
        else:
            raise LLMError(f"Unknown message role: {json.dumps(role)}")
    return converted
