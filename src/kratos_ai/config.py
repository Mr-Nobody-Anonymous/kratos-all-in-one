"""Configuration and low-RAM resource budgets for kratos_ai."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ResourceBudget:
    """Memory and concurrency caps tuned for 16 GB RAM hosts."""

    profile: str = "low_ram_16gb"
    max_concurrent_models: int = 1
    max_concurrent_simulators: int = 1
    max_memory_cache_items: int = 256
    max_trajectory_steps: int = 64
    prefer_subprocess_isolation: bool = True
    lazy_import_heavy_deps: bool = True
    allow_unofficial_providers: bool = False


@dataclass(slots=True)
class SafetyConfig:
    """Deterministic safety limits enforced before actuation or self-edit."""

    simulation_only: bool = True
    require_hitl_for_kinetic: bool = True
    require_hitl_for_self_modify: bool = True
    max_velocity_mps: float = 2.0
    max_altitude_delta_m: float = 3.0
    max_position_step_m: float = 25.0


@dataclass(slots=True)
class ModelPlaneConfig:
    """Model serving routing settings."""

    primary_provider: str = "ollama"
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    default_model: str = "qwen2.5:7b"
    low_vram_fallback: str = "airllm"
    cpu_fallback: str = "kimi-k3-in-c"


@dataclass(slots=True)
class SystemConfig:
    """Top-level configuration loaded from JSON without external YAML parsers."""

    budget: ResourceBudget = field(default_factory=ResourceBudget)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    models: ModelPlaneConfig = field(default_factory=ModelPlaneConfig)
    workspace_dir: str = "workspace"

    @classmethod
    def from_file(cls, path: Path) -> "SystemConfig":
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        b = raw.get("resource_budget", {})
        s = raw.get("safety", {})
        m = raw.get("model_plane", {})
        return cls(
            budget=ResourceBudget(
                profile=raw.get("profile", "low_ram_16gb"),
                max_concurrent_models=int(b.get("max_concurrent_models", 1)),
                max_concurrent_simulators=int(b.get("max_concurrent_simulators", 1)),
                max_memory_cache_items=int(b.get("max_memory_cache_items", 256)),
                max_trajectory_steps=int(b.get("max_trajectory_steps", 64)),
                prefer_subprocess_isolation=bool(b.get("prefer_subprocess_isolation", True)),
                lazy_import_heavy_deps=bool(b.get("lazy_import_heavy_deps", True)),
                allow_unofficial_providers=bool(b.get("allow_unofficial_providers", False)),
            ),
            safety=SafetyConfig(
                simulation_only=bool(s.get("simulation_only", True)),
                require_hitl_for_kinetic=bool(s.get("require_hitl_for_kinetic", True)),
                require_hitl_for_self_modify=bool(s.get("require_hitl_for_self_modify", True)),
                max_velocity_mps=float(s.get("max_velocity_mps", 2.0)),
                max_altitude_delta_m=float(s.get("max_altitude_delta_m", 3.0)),
                max_position_step_m=float(s.get("max_position_step_m", 25.0)),
            ),
            models=ModelPlaneConfig(
                primary_provider=m.get("primary_provider", "ollama"),
                ollama_base_url=m.get("ollama_base_url", "http://127.0.0.1:11434/v1"),
                default_model=m.get("default_model", "qwen2.5:7b"),
                low_vram_fallback=m.get("low_vram_fallback", "airllm"),
                cpu_fallback=m.get("cpu_fallback", "kimi-k3-in-c"),
            ),
            workspace_dir=str(raw.get("workspace_dir", "workspace")),
        )
