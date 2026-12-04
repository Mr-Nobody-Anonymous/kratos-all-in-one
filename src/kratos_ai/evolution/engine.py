"""Plane 5 offline self-evolution coordinator across prompts, code, skills, and policy weights."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from ..c2 import KratosAssetInspector
from ..config import ResourceBudget
from ..knowledge import AllInOneAssetInspector
from ..memory.hub import CollectiveMemoryHub
from ..registry import RepoRegistry
from ..safety.hitl import HITLGate
from ..workspace.contract import AgentWorkspace

EvolutionTarget = Literal["prompts", "code", "skills", "harness_weights", "policy_weights"]

TARGET_BACKENDS: dict[EvolutionTarget, tuple[str, ...]] = {
    "prompts": ("textgrad", "EvoAgentX"),
    "code": ("openevolve", "self_improving_coding_agent", "intercode"),
    "skills": ("ultron", "voyager", "evolver", "a-evolve", "superpowers"),
    "harness_weights": ("sia", "ultron", "ouroboros"),
    "policy_weights": ("deep-neuroevolution", "ray", "DroneSwarmGPT"),
}


@dataclass(frozen=True, slots=True)
class EvolutionPlan:
    """Sequential low-RAM evolution cycle plan."""

    target: EvolutionTarget
    selected_repos: tuple[str, ...]
    populated_repos: dict[str, bool]
    gate_allowed: bool
    gate_reason: str
    crystallized_skill: str | None
    inspected_assets: dict[str, Any] = field(default_factory=dict)


class EvolutionEngine:
    """Coordinates one offline evolution target at a time to stay inside 16 GB RAM."""

    def __init__(
        self,
        budget: ResourceBudget,
        registry: RepoRegistry,
        workspace: AgentWorkspace,
        memory_hub: CollectiveMemoryHub,
        gate: HITLGate,
    ) -> None:
        self.budget = budget
        self.registry = registry
        self.workspace = workspace
        self.memory_hub = memory_hub
        self.gate = gate
        self.aio_inspector = AllInOneAssetInspector()
        self.kratos_inspector = KratosAssetInspector(registry.project_root)

    def run_cycle(self, target: EvolutionTarget, dry_run: bool = True) -> EvolutionPlan:
        if target not in TARGET_BACKENDS:
            raise ValueError(f"Unsupported evolution target: {target}")
        repos = TARGET_BACKENDS[target]
        populated: dict[str, bool] = {}
        inspected_assets: dict[str, Any] = {}
        for name in repos:
            resolved = self.registry.resolve(name)
            populated[name] = resolved.populated
            if resolved.spec.group == "Kratos":
                inspected_assets[name] = self.kratos_inspector.inspect(name, resolved.local_path)
            else:
                inspected_assets[name] = self.aio_inspector.inspect(name, resolved.local_path)

        action_name = "update_weights" if "weights" in target else "mutate_skill"
        decision = self.gate.evaluate(action_name, {"target": target, "dry_run": dry_run})

        crystallized: str | None = None
        if decision.allowed and target == "skills":
            crystallized = self.memory_hub.crystallize_skill_from_memories(kind="pattern", min_hits=1, skill_name="mission_loop")
            if crystallized:
                self.workspace.write_skill(
                    name=crystallized,
                    description="Auto-crystallized workflow from collective trajectory patterns.",
                    body="1. Recall FTS5 memories.\n2. Form drone/robot coalition.\n3. Validate in sim before HITL actuation.",
                )

        return EvolutionPlan(
            target=target,
            selected_repos=repos,
            populated_repos=populated,
            gate_allowed=decision.allowed,
            gate_reason=decision.reason,
            crystallized_skill=crystallized,
            inspected_assets=inspected_assets,
        )
