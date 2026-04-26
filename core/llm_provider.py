"""
core/llm_provider.py
--------------------
The single gateway to all LLM inference in SEKG.

ARCHITECTURAL RULE:
  No agent, route, or utility may import 'ollama' directly.
  All LLM calls go through get_provider().generate() or get_provider().generate_json().
  Swapping providers (Ollama → OpenAI → Claude) requires changing ONE env var.

Providers implemented:
  - OllamaProvider  : local, free, default
  - MockProvider    : deterministic fake responses for unit tests
"""

from __future__ import annotations

import json
import logging
import re
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

import httpx

from config.settings import get_settings

logger = logging.getLogger(__name__)


# ======================================================================
# Abstract base
# ======================================================================

class LLMProvider(ABC):
    """Base class every provider must implement."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """Generate a free-text response."""
        ...

    @abstractmethod
    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
        retries: int = 3,
    ) -> dict[str, Any]:
        """Generate a response and parse it as JSON. Retries on parse failure."""
        ...

    def _extract_json(self, text: str) -> dict[str, Any]:
        """
        Robustly extract JSON from LLM output.
        Handles ```json ... ``` fences, stray leading text, and trailing garbage.
        """
        # Strip markdown code fences
        text = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("```").strip()

        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Find the first { ... } or [ ... ] block
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            start = text.find(start_char)
            end = text.rfind(end_char)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end + 1])
                except json.JSONDecodeError:
                    continue

        raise ValueError(f"Could not extract valid JSON from LLM output:\n{text[:300]}")


# ======================================================================
# Ollama provider (default, free, local)
# ======================================================================

class OllamaProvider(LLMProvider):
    """
    Calls Ollama's OpenAI-compatible REST API.
    Runs entirely locally — no API key, no internet, no cost.
    """

    def __init__(self) -> None:
        s = get_settings()
        self.base_url = s.ollama_base_url.rstrip("/")
        self.model = s.ollama_model
        self.timeout = s.ollama_timeout
        self._client = httpx.Client(timeout=self.timeout)
        logger.info("OllamaProvider initialised — model=%s  url=%s", self.model, self.base_url)

    def _call(
        self,
        prompt: str,
        system: Optional[str],
        temperature: float,
        max_tokens: int,
        json_mode: bool = False,
    ) -> str:
        """Low-level HTTP call to Ollama /api/chat endpoint."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if json_mode:
            payload["format"] = "json"

        try:
            response = self._client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["message"]["content"]
        except httpx.HTTPError as exc:
            logger.error("Ollama HTTP error: %s", exc)
            raise RuntimeError(f"Ollama request failed: {exc}") from exc

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        logger.debug("OllamaProvider.generate  temp=%.2f  prompt_len=%d", temperature, len(prompt))
        return self._call(prompt, system, temperature, max_tokens, json_mode=False)

    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
        retries: int = 3,
    ) -> dict[str, Any]:
        logger.debug("OllamaProvider.generate_json  temp=%.2f  retries=%d", temperature, retries)
        last_error: Exception = RuntimeError("No attempts made")

        for attempt in range(1, retries + 1):
            try:
                raw = self._call(prompt, system, temperature, max_tokens, json_mode=True)
                result = self._extract_json(raw)
                logger.debug("JSON parsed successfully on attempt %d", attempt)
                return result
            except (ValueError, RuntimeError) as exc:
                last_error = exc
                logger.warning("JSON parse attempt %d/%d failed: %s", attempt, retries, exc)
                time.sleep(0.5 * attempt)   # brief back-off before retry

        raise RuntimeError(f"generate_json failed after {retries} attempts: {last_error}") from last_error

    def health_check(self) -> bool:
        """Return True if Ollama is reachable and the model is available."""
        try:
            resp = self._client.get(f"{self.base_url}/api/tags", timeout=5)
            resp.raise_for_status()
            models = [m["name"] for m in resp.json().get("models", [])]
            available = any(self.model in m for m in models)
            if not available:
                logger.warning("Model '%s' not found in Ollama. Available: %s", self.model, models)
            return available
        except Exception as exc:
            logger.error("Ollama health check failed: %s", exc)
            return False


# ======================================================================
# Mock provider (for tests — no Ollama required)
# ======================================================================

class MockProvider(LLMProvider):
    """
    Returns canned responses without calling any LLM.
    Used in unit tests and CI pipelines where Ollama isn't running.
    """

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        return (
            "This is a mock response about AI Safety and Alignment. "
            "RLHF is a technique for aligning large language models with human preferences."
        )

    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
        retries: int = 3,
    ) -> dict[str, Any]:
        # Returns a minimal valid ExtractionOutput shape
        return {
            "claims": [
                {
                    "text": "RLHF reduces harmful outputs in large language models.",
                    "claim_type": "factual",
                    "confidence": 0.82,
                }
            ],
            "topics": ["ai alignment", "reinforcement learning"],
            "entities": [
                {"name": "RLHF", "entity_type": "technique"},
                {"name": "large language models", "entity_type": "concept"},
            ],
            "relationships": [],
        }


# ======================================================================
# Factory
# ======================================================================

_provider_instance: Optional[LLMProvider] = None


def get_provider() -> LLMProvider:
    """
    Return the singleton LLM provider configured in settings.
    This is the ONLY function the rest of the codebase should call.

    Usage:
        from core.llm_provider import get_provider
        provider = get_provider()
        answer = provider.generate("What is mesa-optimisation?")
    """
    global _provider_instance
    if _provider_instance is None:
        provider_name = get_settings().llm_provider.lower()
        if provider_name == "ollama":
            _provider_instance = OllamaProvider()
        elif provider_name == "mock":
            _provider_instance = MockProvider()
        else:
            raise ValueError(
                f"Unknown LLM_PROVIDER='{provider_name}'. "
                "Valid options: 'ollama', 'mock'"
            )
        logger.info("LLM provider initialised: %s", type(_provider_instance).__name__)
    return _provider_instance


def reset_provider() -> None:
    """Force re-initialisation on next get_provider() call. Useful in tests."""
    global _provider_instance
    _provider_instance = None
