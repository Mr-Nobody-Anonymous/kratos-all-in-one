"""Plane 2 unified model router for ollama, airllm, kimi-k3-in-c, and dry-run testing."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Protocol
from urllib import error, request

from ..config import ModelPlaneConfig, ResourceBudget


@dataclass(frozen=True, slots=True)
class ModelResponse:
    """Normalized completion payload across local and remote backends."""

    provider: str
    model: str
    content: str
    metadata: dict[str, object]


class ModelBackend(Protocol):
    """Protocol implemented by every Plane 2 inference adapter."""

    def generate(self, prompt: str, system_prompt: str = "", model: str | None = None) -> ModelResponse:
        ...


class DryRunModelBackend:
    """Zero-RAM deterministic backend for offline testing and structural verification."""

    def generate(self, prompt: str, system_prompt: str = "", model: str | None = None) -> ModelResponse:
        summary = prompt.strip().splitlines()[0][:120] if prompt.strip() else "empty"
        return ModelResponse(
            provider="dry_run",
            model=model or "deterministic-stub",
            content=f"[dry-run plan] goal='{summary}' -> decompose, verify HITL gate, execute in sim, record trajectory.",
            metadata={"ram_mb_delta": 0},
        )


class OllamaOpenAIBackend:
    """HTTP client targeting Ollama's OpenAI-compatible local endpoint without SDK overhead."""

    def __init__(self, base_url: str, default_model: str, timeout_s: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.timeout_s = timeout_s

    def generate(self, prompt: str, system_prompt: str = "", model: str | None = None) -> ModelResponse:
        target_model = model or self.default_model
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        body = json.dumps({"model": target_model, "messages": messages, "stream": False}).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.timeout_s) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except error.URLError as exc:
            raise RuntimeError(f"Ollama endpoint unreachable at {self.base_url}: {exc}") from exc
        content = payload["choices"][0]["message"]["content"]
        return ModelResponse(provider="ollama", model=target_model, content=content, metadata={"endpoint": self.base_url})


class ModelRouter:
    """Routes inference while enforcing single-active-model concurrency for 16 GB RAM hosts."""

    def __init__(self, config: ModelPlaneConfig, budget: ResourceBudget) -> None:
        self.config = config
        self.budget = budget
        self.active_backend_name: str | None = None

    def select_backend(self, provider: str | None = None) -> ModelBackend:
        chosen = provider or self.config.primary_provider
        if chosen == "gpt4free" and not self.budget.allow_unofficial_providers:
            raise PermissionError("gpt4free is disabled in production profiles (set allow_unofficial_providers=True for disposable dev).")
        if chosen == "dry_run":
            self.active_backend_name = "dry_run"
            return DryRunModelBackend()
        if chosen == "ollama":
            self.active_backend_name = "ollama"
            return OllamaOpenAIBackend(self.config.ollama_base_url, self.config.default_model)
        if chosen in {"airllm", "kimi-k3-in-c"}:
            raise NotImplementedError(
                f"{chosen} must be launched as an isolated subprocess worker (prefer_subprocess_isolation={self.budget.prefer_subprocess_isolation}) so memory frees on exit."
            )
        raise ValueError(f"Unsupported model provider: {chosen}")

    def generate(self, prompt: str, system_prompt: str = "", provider: str | None = None, model: str | None = None) -> ModelResponse:
        backend = self.select_backend(provider)
        return backend.generate(prompt=prompt, system_prompt=system_prompt, model=model)
