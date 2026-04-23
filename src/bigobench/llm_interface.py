"""Unified LLM client: Groq (default), Gemini, Ollama, with on-disk cache."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Any

import httpx
from diskcache import Cache

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    text: str
    model: str
    backend: str
    cached: bool = False
    raw: dict[str, Any] | None = None


class LLMBackendError(Exception):
    pass


class _Backend:
    name: str = "abstract"

    def complete(self, prompt: str, model: str, *, temperature: float, max_tokens: int, system: str | None) -> str:
        raise NotImplementedError


class GroqBackend(_Backend):
    name = "groq"
    base_url = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def complete(self, prompt, model, *, temperature, max_tokens, system):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        r = httpx.post(
            self.base_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]


class GeminiBackend(_Backend):
    name = "gemini"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def complete(self, prompt, model, *, temperature, max_tokens, system):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.api_key}"
        content = (system + "\n\n" + prompt) if system else prompt
        r = httpx.post(
            url,
            json={
                "contents": [{"parts": [{"text": content}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
            },
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]


class OllamaBackend(_Backend):
    name = "ollama"

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def complete(self, prompt, model, *, temperature, max_tokens, system):
        url = f"{self.base_url}/chat/completions"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        r = httpx.post(
            url,
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=120,
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]


class StubBackend(_Backend):
    """Deterministic offline fallback. Returns a trivial Python stub solution."""

    name = "stub"

    def complete(self, prompt, model, *, temperature, max_tokens, system):
        if "target complexity" in prompt.lower() or "constrained" in prompt.lower():
            return "```python\ndef solve(*args, **kwargs):\n    return 0\n```"
        if "classify" in prompt.lower() or "big-o" in prompt.lower():
            return "O(n)"
        return "```python\ndef solve(*args, **kwargs):\n    return 0\n```"


class LLMClient:
    def __init__(
        self,
        backend: str = "groq",
        *,
        cache_dir: str | None = ".cache/llm",
        retries: int = 3,
    ):
        self.backend_name = backend
        self.retries = retries
        self.cache = Cache(cache_dir) if cache_dir else None
        self.backend = self._make_backend(backend)

    @staticmethod
    def _make_backend(name: str) -> _Backend:
        if name == "groq":
            key = os.environ.get("GROQ_API_KEY")
            if not key:
                logger.warning("GROQ_API_KEY missing — using stub backend.")
                return StubBackend()
            return GroqBackend(key)
        if name == "gemini":
            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                logger.warning("GEMINI_API_KEY missing — using stub backend.")
                return StubBackend()
            return GeminiBackend(key)
        if name == "ollama":
            url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
            return OllamaBackend(url)
        if name == "stub":
            return StubBackend()
        raise LLMBackendError(f"Unknown backend: {name}")

    def _cache_key(self, model: str, prompt: str, system: str | None, temperature: float) -> str:
        h = hashlib.sha256()
        h.update(self.backend_name.encode())
        h.update(b"\0")
        h.update(model.encode())
        h.update(b"\0")
        h.update((system or "").encode())
        h.update(b"\0")
        h.update(prompt.encode())
        h.update(b"\0")
        h.update(f"{temperature:.4f}".encode())
        return h.hexdigest()

    def complete(
        self,
        prompt: str,
        model: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        system: str | None = None,
    ) -> LLMResponse:
        if self.cache is not None:
            ck = self._cache_key(model, prompt, system, temperature)
            hit = self.cache.get(ck)
            if hit is not None:
                return LLMResponse(text=hit, model=model, backend=self.backend_name, cached=True)

        last_exc: Exception | None = None
        for attempt in range(self.retries):
            try:
                text = self.backend.complete(
                    prompt, model, temperature=temperature, max_tokens=max_tokens, system=system
                )
                if self.cache is not None:
                    self.cache.set(ck, text)
                return LLMResponse(text=text, model=model, backend=self.backend_name)
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                wait = 2**attempt
                logger.warning("LLM attempt %d/%d failed: %s. Retrying in %ds.", attempt + 1, self.retries, exc, wait)
                time.sleep(wait)
        logger.error("All LLM attempts failed (%s). Falling back to stub.", last_exc)
        stub = StubBackend()
        text = stub.complete(prompt, model, temperature=temperature, max_tokens=max_tokens, system=system)
        return LLMResponse(text=text, model=model, backend="stub-fallback")
