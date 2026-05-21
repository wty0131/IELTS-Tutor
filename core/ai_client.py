"""AI client wrapper — supports Claude (Anthropic) and DeepSeek/OpenAI-compatible APIs."""
from __future__ import annotations

import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Any

from core.config import get_config

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "data" / "ai_cache"


class AIClient:
    """Multi-provider AI client with caching and self-review support.

    Supports:
    - deepseek: DeepSeek API (OpenAI-compatible, https://api.deepseek.com)
    - openai: OpenAI API
    - claude: Anthropic Claude API
    """

    def __init__(self, model: str | None = None) -> None:
        self._config = get_config()
        self.provider = self._config.ai_provider
        self.model = model or self._config.ai_model
        self._client = None
        self._cache_enabled = self._config.get("ai.cache_responses", True)
        if self._cache_enabled:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)

    @property
    def is_available(self) -> bool:
        return self._config.ai_api_key is not None

    # ---- Provider-specific client initialization ----

    def _get_client(self):
        if self._client is not None:
            return self._client

        api_key = self._config.ai_api_key
        if not api_key:
            return None

        provider = self.provider

        if provider in ("deepseek", "openai"):
            try:
                from openai import OpenAI
            except ImportError:
                logger.warning("openai package not installed — run: pip install openai")
                return None

            base_url = self._config.ai_base_url if provider == "deepseek" else None
            self._client = OpenAI(
                api_key=api_key,
                base_url=base_url,
            )
            logger.info("AI client ready: provider=%s model=%s", provider, self.model)
            return self._client

        elif provider == "claude":
            try:
                from anthropic import Anthropic
            except ImportError:
                logger.warning("anthropic package not installed")
                return None

            self._client = Anthropic(api_key=api_key)
            logger.info("AI client ready: provider=claude model=%s", self.model)
            return self._client

        logger.error("Unknown AI provider: %s", provider)
        return None

    # ---- Main send method ----

    def send(
        self,
        prompt: str,
        system: str = "",
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Send a prompt and return the response text. Supports all providers."""
        if temperature is None:
            temperature = self._config.get("ai.temperature_generation", 0.7)
        if max_tokens is None:
            max_tokens = self._config.get("ai.max_tokens", 4096)

        # Check cache
        cache_key = self._cache_key(prompt, system, temperature)
        if self._cache_enabled:
            cached = self._read_cache(cache_key)
            if cached is not None:
                logger.debug("AI cache hit: %s", cache_key[:8])
                return cached

        if not self.is_available:
            logger.warning("AI API key not set — returning empty")
            return ""

        client = self._get_client()
        if client is None:
            return ""

        start = time.monotonic()
        try:
            text = self._call_api(client, prompt, system, temperature, max_tokens)
            latency = int((time.monotonic() - start) * 1000)
            logger.info(
                "AI call: provider=%s model=%s latency=%dms",
                self.provider, self.model, latency,
            )

            if self._cache_enabled and text:
                self._write_cache(cache_key, text)

            return text
        except Exception as e:
            logger.error("AI call failed: %s", e)
            return ""

    def _call_api(
        self, client, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        """Route the call to the correct API format."""
        if self.provider in ("deepseek", "openai"):
            return self._call_openai(client, prompt, system, temperature, max_tokens)
        elif self.provider == "claude":
            return self._call_claude(client, prompt, system, temperature, max_tokens)
        return ""

    def _call_openai(
        self, client, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        """OpenAI-compatible API call (DeepSeek, OpenAI, etc.)."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        resp = client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        choice = resp.choices[0] if resp.choices else None
        return choice.message.content if choice and choice.message else ""

    def _call_claude(
        self, client, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        """Anthropic Claude API call."""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system

        resp = client.messages.create(**kwargs)
        return resp.content[0].text if resp.content else ""

    # ---- Self-review ----

    def send_with_self_review(
        self,
        prompt: str,
        system: str = "",
        review_type: str = "general",
        temperature: float | None = None,
    ) -> dict[str, Any]:
        """Send a prompt AND run self-review on the output."""
        from ai.self_review import review_output

        raw = self.send(prompt, system=system, temperature=temperature)
        if not raw:
            return {
                "raw_output": "",
                "reviewed_output": "",
                "review_passed": True,
                "issues": [],
            }
        return review_output(self, raw, review_type)

    # ---- Cache helpers ----

    def _cache_key(self, prompt: str, system: str, temperature: float) -> str:
        data = f"{self.provider}:{self.model}:{temperature}:{system}:{prompt}"
        return hashlib.sha256(data.encode()).hexdigest()

    def _read_cache(self, key: str) -> str | None:
        cache_file = CACHE_DIR / f"{key}.txt"
        if cache_file.exists():
            try:
                return cache_file.read_text(encoding="utf-8")
            except Exception:
                return None
        return None

    def _write_cache(self, key: str, text: str) -> None:
        try:
            (CACHE_DIR / f"{key}.txt").write_text(text, encoding="utf-8")
        except Exception:
            pass


# Singleton
_ai_client: AIClient | None = None


def get_ai_client() -> AIClient:
    global _ai_client
    if _ai_client is None:
        _ai_client = AIClient()
    return _ai_client
