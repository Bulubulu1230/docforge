"""AI Client — HTTP client for LLM APIs with chain-of-thought support."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore


@dataclass
class TokenUsage:
    """Track token usage across API calls."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    requests: int = 0

    def add(self, prompt: int, completion: int) -> None:
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        self.total_tokens += prompt + completion
        self.requests += 1

    def __str__(self) -> str:
        return (
            f"TokenUsage(requests={self.requests}, "
            f"prompt={self.prompt_tokens:,}, "
            f"completion={self.completion_tokens:,}, "
            f"total={self.total_tokens:,})"
        )


@dataclass
class ChatMessage:
    role: str  # system | user | assistant
    content: str


class AIClient:
    """HTTP client for OpenAI-compatible LLM APIs with chain-of-thought prompting."""

    DEFAULT_BASE_URL = "https://api.openai.com/v1"
    DEFAULT_MODEL = "gpt-4"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "",
        base_url: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
        timeout: float = 120.0,
    ):
        self.api_key = api_key
        self.model = model or self.DEFAULT_MODEL
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.usage = TokenUsage()
        self._history: list[ChatMessage] = []

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def chat(self, prompt: str, *, system: str = "") -> str:
        """Send a chat completion request. Returns assistant response."""
        if httpx is None:
            raise ImportError("httpx is required: pip install httpx")

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()

        data = resp.json()
        content = data["choices"][0]["message"]["content"]

        # Track usage
        usage = data.get("usage", {})
        self.usage.add(
            prompt=usage.get("prompt_tokens", 0),
            completion=usage.get("completion_tokens", 0),
        )

        self._history.append(ChatMessage(role="user", content=prompt))
        self._history.append(ChatMessage(role="assistant", content=content))

        return content

    def chain_of_thought(self, prompt: str, *, steps: list[str] | None = None) -> str:
        """
        Multi-step chain-of-thought reasoning.

        Sends an initial prompt, then iteratively refines through reasoning steps.
        """
        if steps is None:
            steps = [
                "Analyze the structure and identify key components.",
                "Identify patterns, dependencies, and architectural decisions.",
                "Summarize findings in clear, actionable documentation.",
            ]

        current = prompt
        for i, step in enumerate(steps, 1):
            refinement = f"Step {i}/{len(steps)}: {step}\n\nBased on: {current}"
            current = self.chat(refinement, system="You are a senior software architect creating documentation. Be precise and thorough.")

        return current

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def summarize_code(self, code: str, language: str = "python") -> str:
        """Generate a summary of a code snippet."""
        return self.chat(
            f"Summarize this {language} code in 2-3 sentences:\n\n```{language}\n{code}\n```",
            system="You are a code documentation expert. Be concise.",
        )

    def describe_function(self, signature: str, docstring: str = "") -> str:
        """Generate a description for a function."""
        prompt = f"Describe this function:\nSignature: `{signature}`"
        if docstring:
            prompt += f"\nExisting docstring: {docstring}"
        return self.chat(prompt, system="Write clear, concise function documentation.")

    @property
    def history(self) -> list[dict[str, str]]:
        return [{"role": m.role, "content": m.content} for m in self._history]
