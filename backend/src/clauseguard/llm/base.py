"""Base protocols, dataclasses, and exceptions for LLM providers."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol, runtime_checkable


class LLMError(Exception):
    """Base exception for LLM provider errors."""


class LLMTimeoutError(LLMError):
    """Provider timed out during generation."""


class LLMAuthError(LLMError):
    """Provider authentication failed (invalid or missing API key)."""


class LLMDisabledError(LLMError):
    """LLM provider is disabled or not configured."""


class LLMEmptyResponseError(LLMError):
    """Provider returned an empty or whitespace-only response."""


class LLMTruncatedError(LLMError):
    """A streamed reply stopped at the output length limit, so the text sent so far is incomplete."""


# How providers say "stopped at the output length limit" (OpenAI-compatible, Anthropic).
LENGTH_STOP_REASONS = frozenset({"length", "max_tokens"})


@dataclass(frozen=True)
class LLMResponse:
    """Standardized response from an LLM call."""

    content: str
    token_count: int
    latency_ms: int
    model: str
    stop_reason: str = "end_turn"

    @property
    def truncated(self) -> bool:
        """True if the reply stopped at the output length limit and is incomplete."""
        return self.stop_reason in LENGTH_STOP_REASONS


@dataclass(frozen=True)
class ModelInfo:
    """Metadata describing a provider model."""

    provider: str
    model: str
    streaming_supported: bool = True
    context_window: int = 128000


@runtime_checkable
class LLMProvider(Protocol):
    """Protocol for pluggable LLM backends."""

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        stop: list[str] | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Execute a non-streaming completion.

        A reply cut off at the default output limit is retried once with twice the limit.
        Passing max_tokens sets the limit for this call and turns that retry off.
        """
        ...

    def stream(
        self,
        prompt: str,
        *,
        system: str | None = None,
        stop: list[str] | None = None,
    ) -> Iterator[str]:
        """Stream response tokens."""
        ...

    def get_model_info(self) -> ModelInfo:
        """Return model metadata."""
        ...

    def is_available(self) -> bool:
        """Check if provider is configured and reachable."""
        ...
