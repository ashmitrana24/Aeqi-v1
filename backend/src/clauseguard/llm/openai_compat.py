"""OpenAI-compatible LLM provider implementation for OpenAI, Ollama, vLLM, etc."""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Iterator
from typing import Any

import httpx

from clauseguard.llm.base import (
    LENGTH_STOP_REASONS,
    LLMAuthError,
    LLMEmptyResponseError,
    LLMError,
    LLMProvider,
    LLMResponse,
    LLMTimeoutError,
    LLMTruncatedError,
    ModelInfo,
)

logger = logging.getLogger(__name__)


class OpenAICompatProvider(LLMProvider):
    """Provider for OpenAI-compatible Chat Completions endpoints."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout_seconds: float = 30.0,
        api_base: str | None = None,
        provider_name: str = "openai",
    ) -> None:
        self.api_key = api_key or ""
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds
        self.provider_name = provider_name
        base = (api_base.rstrip("/") if api_base else "https://api.openai.com/v1")
        if not base.endswith("/chat/completions"):
            self.endpoint = f"{base}/chat/completions"
        else:
            self.endpoint = base

    def is_available(self) -> bool:
        # If ollama or local endpoint, api_key can be empty or "ollama"
        if self.provider_name in ("ollama", "local"):
            return True
        return bool(self.api_key and self.api_key.strip())

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            provider=self.provider_name,
            model=self.model,
            streaming_supported=True,
            context_window=128000,
        )

    def _headers(self) -> dict[str, str]:
        headers = {"content-type": "application/json"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        elif self.provider_name not in ("ollama", "local"):
            raise LLMAuthError(f"{self.provider_name} API key is missing. Set LLM_API_KEY.")
        return headers

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        stop: list[str] | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }
        if stop:
            payload["stop"] = stop

        spent_tokens = 0
        for empty_attempt in range(2):
            resp = None
            t0 = time.perf_counter()
            for attempt in range(10):
                try:
                    with httpx.Client(timeout=self.timeout_seconds) as client:
                        resp = client.post(self.endpoint, headers=self._headers(), json=payload)
                except httpx.TimeoutException as exc:
                    if attempt == 9:
                        raise LLMTimeoutError(f"Request to {self.endpoint} timed out after {self.timeout_seconds}s") from exc
                    time.sleep(2.0)
                    continue
                except httpx.RequestError as exc:
                    if attempt == 9:
                        raise LLMError(f"Connection error to {self.endpoint}: {exc}") from exc
                    time.sleep(2.0)
                    continue

                if resp.status_code == 429 and attempt < 9:
                    retry_after = resp.headers.get("retry-after")
                    raw_wait = None
                    if retry_after:
                        try:
                            raw_wait = float(retry_after)
                        except Exception:
                            pass
                    if raw_wait is None:
                        m = re.search(r"try again in (?:(\d+)m)?([\d\.]+)s", resp.text)
                        if m:
                            raw_wait = float(m.group(1) or 0) * 60.0 + float(m.group(2)) + 1.0
                    if raw_wait is not None:
                        wait_sec = min(360.0, max(2.0, raw_wait))
                    else:
                        wait_sec = min(60.0, 3.0 * (attempt + 1))
                    logger.warning("Rate limit 429 (%s), waiting %.2fs (attempt %d/9)...", resp.text[:150], wait_sec, attempt + 1)
                    time.sleep(wait_sec)
                    continue
                break

            elapsed_ms = int((time.perf_counter() - t0) * 1000)

            if resp is None:
                raise LLMError("No response received from LLM endpoint")
            if resp.status_code == 401:
                raise LLMAuthError(f"Authentication failed: {resp.text}")
            if resp.status_code >= 400:
                raise LLMError(f"API error ({resp.status_code}): {resp.text}")

            data = resp.json()
            choices = data.get("choices", [])
            if not choices:
                raise LLMError(f"No choices returned from {self.endpoint}")

            msg = choices[0].get("message", {})
            text = msg.get("content", "") or ""
            usage = data.get("usage", {})
            tokens = usage.get("completion_tokens", max(1, len(text.split())))
            stop_reason = choices[0].get("finish_reason", "stop")

            spent_tokens += tokens
            if stop_reason in LENGTH_STOP_REASONS and empty_attempt == 0 and max_tokens is None:
                # Reasoning models can spend most of the limit before the visible answer starts.
                payload["max_tokens"] = self.max_tokens * 2
                if text.strip():
                    logger.warning("Reply from %s was cut off at %d tokens; retrying once with %d.", self.model, self.max_tokens, payload["max_tokens"])
                    continue

            if not text.strip():
                if empty_attempt == 0:
                    logger.warning(
                        "Empty or whitespace-only response from %s (model=%s, stop_reason=%s); retrying once...",
                        self.endpoint,
                        self.model,
                        stop_reason,
                    )
                    time.sleep(1.0)
                    continue
                raise LLMEmptyResponseError(
                    f"Empty or whitespace-only response from {self.model} after retry (stop_reason={stop_reason})"
                )

            return LLMResponse(
                content=text,
                token_count=spent_tokens,
                latency_ms=elapsed_ms,
                model=self.model,
                stop_reason=stop_reason,
            )
        raise LLMEmptyResponseError(f"Empty response from {self.model} after retry")

    def stream(
        self,
        prompt: str,
        *,
        system: str | None = None,
        stop: list[str] | None = None,
    ) -> Iterator[str]:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
        }
        if stop:
            payload["stop"] = stop

        for empty_attempt in range(2):
            yielded_any = False
            cut_off = False
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    with client.stream("POST", self.endpoint, headers=self._headers(), json=payload) as resp:
                        if resp.status_code == 401:
                            raise LLMAuthError(f"Authentication failed: {resp.text}")
                        if resp.status_code >= 400:
                            raise LLMError(f"Streaming error ({resp.status_code})")

                        for line in resp.iter_lines():
                            line = line.strip()
                            if not line or not line.startswith("data:"):
                                continue
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            try:
                                evt = json.loads(data_str)
                            except json.JSONDecodeError:
                                continue

                            choices = evt.get("choices", [])
                            if choices:
                                if choices[0].get("finish_reason") in LENGTH_STOP_REASONS:
                                    cut_off = True
                                delta = choices[0].get("delta", {})
                                text_piece = delta.get("content", "")
                                if text_piece:
                                    yield text_piece
                                    if text_piece.strip():
                                        yielded_any = True
            except httpx.TimeoutException as exc:
                raise LLMTimeoutError(f"Stream timed out after {self.timeout_seconds}s") from exc
            except httpx.RequestError as exc:
                raise LLMError(f"Streaming error: {exc}") from exc

            if yielded_any:
                if cut_off:
                    raise LLMTruncatedError(f"Stream from {self.model} was cut off at {payload['max_tokens']} tokens")
                return
            if empty_attempt == 0:
                if cut_off:
                    payload["max_tokens"] = self.max_tokens * 2
                logger.warning("Empty stream from %s (model=%s); retrying once...", self.endpoint, self.model)
                time.sleep(1.0)
                continue
            raise LLMEmptyResponseError(f"Empty stream from {self.model} after retry")
        raise LLMEmptyResponseError(f"Empty stream from {self.model} after retry")
