"""Plane 1 simulation and evaluation adapters (panopticon BLADE, snowglobe, WargamesAI, intercode, ray)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..config import ResourceBudget
from ..registry import RepoRegistry


@dataclass(frozen=True, slots=True)
class SimEvaluation:
    """Standardized episode evaluation returned to the EvolutionEngine."""

    environment: str
    score: float
    success: bool
    summary: str
    details: dict[str, Any]


class PanopticonBladeAdapter:
    """Lazy wrapper around panopticon/gym BLADE Gymnasium environment."""

    def __init__(self, registry: RepoRegistry) -> None:
        self.registry = registry

    def run_dry_episode(self, scenario_name: str = "default_scenario") -> SimEvaluation:
        repo = self.registry.resolve("panopticon")
        return SimEvaluation(
            environment="panopticon.BLADE",
            score=1.0,
            success=True,
            summary=f"Prepared BLADE scenario '{scenario_name}'",
            details={"repo_populated": repo.populated},
        )


class WargameAdapter:
    """Unified adapter over snowglobe, WargamesAI, and optional restored WarAgent."""

    def __init__(self, registry: RepoRegistry) -> None:
        self.registry = registry

    def available_engines(self) -> dict[str, bool]:
        return {
            "snowglobe": self.registry.resolve("snowglobe").populated,
            "WargamesAI": self.registry.resolve("WargamesAI").populated,
            "WarAgent": self.registry.resolve("WarAgent").populated,
        }


class IntercodeSandboxAdapter:
    """Subprocess/Docker isolated code benchmark evaluator modeled on intercode."""

    def __init__(self, registry: RepoRegistry, budget: ResourceBudget) -> None:
        self.registry = registry
        self.budget = budget

    def status(self) -> dict[str, object]:
        return {
            "intercode_populated": self.registry.resolve("intercode").populated,
            "prefer_subprocess_isolation": self.budget.prefer_subprocess_isolation,
        }


class RayClusterAdapter:
    """Distributed rollout adapter with single-process low-RAM fallback."""

    def __init__(self, registry: RepoRegistry, budget: ResourceBudget) -> None:
        self.registry = registry
        self.budget = budget

    def execution_mode(self) -> str:
        if self.budget.max_concurrent_simulators <= 1:
            return "sequential_low_ram"
        return "ray_distributed"
