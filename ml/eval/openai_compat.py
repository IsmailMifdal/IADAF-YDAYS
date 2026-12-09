"""Helpers for OpenAI-compatible APIs (llama.cpp / TRT-LLM / Qwen)."""

from __future__ import annotations

import os
from typing import Any


def message_text(message: dict[str, Any] | None) -> str:
    """Extract assistant text; tolerate null content + reasoning_content (Qwen3)."""
    if not message:
        return ""
    content = message.get("content")
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text") or block.get("content") or ""))
        content = "".join(parts)
    if isinstance(content, str) and content.strip():
        return content
    # Thinking models may spend the whole budget on reasoning and leave content null
    for key in ("reasoning_content", "reasoning", "refusal"):
        alt = message.get(key)
        if isinstance(alt, str) and alt.strip():
            return alt
    return ""


def completion_text(body: dict[str, Any]) -> str:
    choices = body.get("choices") or []
    if not choices:
        return ""
    choice = choices[0] or {}
    msg = choice.get("message") or choice.get("delta") or {}
    text = message_text(msg if isinstance(msg, dict) else {})
    if text:
        return text
    # rare: plain text completion
    t = choice.get("text")
    return t if isinstance(t, str) else ""


def chat_payload(
    model: str,
    messages: list[dict[str, str]],
    *,
    temperature: float | None = None,
    max_tokens: int = 600,
    disable_thinking: bool = True,
) -> dict[str, Any]:
    """Build a chat/completions body; try to disable Qwen thinking when possible."""
    if temperature is None:
        # 0.1 unseeded flips ~10 % of gold items between two runs of the same
        # engine. IADAF_EVAL_TEMPERATURE=0 makes A/B comparisons meaningful.
        temperature = float(os.environ.get("IADAF_EVAL_TEMPERATURE", "0.1"))
    body: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    if disable_thinking:
        # Qwen3 chat template; TRT-LLM rejects top-level enable_thinking (extra_forbidden)
        body["chat_template_kwargs"] = {"enable_thinking": False}
    return body
