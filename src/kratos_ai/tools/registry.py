"""Unified callable tool layer exposing every one of the 43 Kratos + All-in-One repos.

Each repository is wrapped as a structured tool with:
- OpenAI/MCP-compatible JSON schema
- Verification of the real internal source modules present on disk
- HITL safety gating for kinetic or self-modifying actions
- Low-RAM dry-run execution by default and guarded live dispatch
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..c2 import KratosAssetInspector
from ..catalog import REPO_CATALOG, RepoSpec, catalog_by_tool
from ..config import ResourceBudget
from ..knowledge import AllInOneAssetInspector
from ..registry import RepoRegistry
from ..safety.hitl import HITLGate


@dataclass(frozen=True, slots=True)
class ToolInvocationResult:
    """Result returned when an AI agent or CLI calls one of the 43 repository tools."""

    tool_name: str
    repo_name: str
    group: str
    plane: str
    ok: bool
    dry_run: bool
    populated: bool
    verified_modules: list[str]
    missing_modules: list[str]
    entrypoint_hint: str
    gate_reason: str
    payload: dict[str, Any]


class UnifiedToolRegistry:
    """Turns all 43 cloned repositories into uniform, safety-gated callable tools."""

    def __init__(self, registry: RepoRegistry, gate: HITLGate, budget: ResourceBudget) -> None:
        self.registry = registry
        self.gate = gate
        self.budget = budget
        self._by_tool = catalog_by_tool()
        self.kratos_inspector = KratosAssetInspector(registry.project_root)
        self.aio_inspector = AllInOneAssetInspector()

    def list_tools(self) -> list[RepoSpec]:
        return list(REPO_CATALOG)

    def export_mcp_tools(self) -> list[dict[str, Any]]:
        """Return MCP-compatible tool definitions for every repository in the catalog."""
        tools: list[dict[str, Any]] = []
        for spec in REPO_CATALOG:
            tools.append({
                "name": spec.tool_name,
                "description": f"[{spec.group} | {spec.plane}] {spec.role} (source: {spec.name})",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "description": "Operation or task to dispatch to this repository tool", "default": "inspect"},
                        "params": {"type": "object", "description": "Optional arguments (coordinates, scenario, prompt, target)"},
                        "dry_run": {"type": "boolean", "description": "Keep low-RAM dry-run mode without launching external processes", "default": True},
                    },
                    "required": [],
                },
            })
        return tools

    def export_openai_tools(self) -> list[dict[str, Any]]:
        """Return OpenAI function-calling tool definitions for all 43 repos."""
        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["inputSchema"],
                },
            }
            for t in self.export_mcp_tools()
        ]

    @staticmethod
    def _inspect_modules(repo_path: Path | None, expected: tuple[str, ...]) -> tuple[list[str], list[str]]:
        if repo_path is None:
            return [], list(expected)
        verified: list[str] = []
        missing: list[str] = []
        for rel in expected:
            if (repo_path / rel).exists():
                verified.append(rel)
            else:
                missing.append(rel)
        return verified, missing

    def select_for_mission(self, mission: str) -> list[str]:
        """Select relevant repo tools across Kratos and All-in-One for a mission string."""
        text = mission.lower()
        selected = ["hermes_runtime", "ultron_hub", "a_evolve_workspace"]
        if any(k in text for k in ("drone", "fly", "air", "uav", "swarm", "recon", "survey")):
            selected.extend(["mavsdk_drone_agent", "swarm_strategist_sim", "px4_autopilot", "panopticon_blade_env"])
        if any(k in text for k in ("rover", "robot", "ground", "nav", "corridor", "waypoint", "amr")):
            selected.extend(["nav2_stack", "rbot_amr_sim", "linorobot2_amr", "llm_mobile_waypoint_planner"])
        if any(k in text for k in ("wargame", "strategy", "crisis", "conflict", "red team", "tactical")):
            selected.extend(["panopticon_blade_env", "snowglobe_wargame", "wargames_ai_umpire"])
        if any(k in text for k in ("code", "evolve", "train", "optimize", "skill", "fix")):
            selected.extend(["aider_coder", "openevolve_code_search", "textgrad_optimizer", "intercode_sandbox"])
        if not any(k in text for k in ("drone", "fly", "air", "uav", "swarm", "recon", "survey", "rover", "robot", "ground", "nav")):
            selected.extend(["ollama_server", "evoagentx_workflow"])
        return list(dict.fromkeys(selected))

    def invoke(self, tool_name: str, action: str = "inspect", params: dict[str, Any] | None = None, dry_run: bool = True) -> ToolInvocationResult:
        if tool_name not in self._by_tool:
            raise KeyError(f"Unknown repository tool: {tool_name}")
        spec = self._by_tool[tool_name]
        params = params or {}

        resolved = self.registry.resolve(spec.name)
        verified, missing = self._inspect_modules(resolved.local_path, spec.source_modules)
        assets = (
            self.kratos_inspector.inspect(spec.name, resolved.local_path, params=params)
            if spec.group == "Kratos"
            else self.aio_inspector.inspect(spec.name, resolved.local_path, probe_network=(action == "probe"))
        )
        is_populated = resolved.populated or assets.get("source") == "git_head"

        if dry_run or action in {"inspect", "status", "list"}:
            gate_action = action
        elif spec.hitl_gated and spec.plane in {"plane_0_control", "plane_1_simulation", "plane_3_runtime_embodied"} and spec.name != "aider":
            gate_action = "takeoff"
        elif spec.hitl_gated:
            gate_action = "mutate_skill"
        else:
            gate_action = action
        decision = self.gate.evaluate(gate_action, params)
        if not decision.allowed:
            return ToolInvocationResult(
                tool_name=spec.tool_name,
                repo_name=spec.name,
                group=spec.group,
                plane=spec.plane,
                ok=False,
                dry_run=dry_run,
                populated=resolved.populated,
                verified_modules=verified,
                missing_modules=missing,
                entrypoint_hint=spec.entrypoint_hint,
                gate_reason=decision.reason,
                payload={"blocked": True, "caveat": spec.caveat},
            )

        if spec.name == "gpt4free" and not self.budget.allow_unofficial_providers:
            return ToolInvocationResult(
                tool_name=spec.tool_name,
                repo_name=spec.name,
                group=spec.group,
                plane=spec.plane,
                ok=False,
                dry_run=dry_run,
                populated=resolved.populated,
                verified_modules=verified,
                missing_modules=missing,
                entrypoint_hint=spec.entrypoint_hint,
                gate_reason="Disabled: allow_unofficial_providers=False",
                payload={"caveat": spec.caveat},
            )

        payload: dict[str, Any] = {
            "action": action,
            "source_mode": resolved.source_mode if resolved.populated else ("git_head" if is_populated else resolved.source_mode),
            "local_path": str(resolved.local_path) if resolved.local_path else None,
            "upstream_url": spec.upstream_url,
            "adapter_target": spec.adapter_target,
            "footprint": spec.footprint,
            "os_target": spec.os_target,
            "clamped_params": decision.clamped_params,
            "assets": assets,
            "caveat": spec.caveat,
        }
        return ToolInvocationResult(
            tool_name=spec.tool_name,
            repo_name=spec.name,
            group=spec.group,
            plane=spec.plane,
            ok=True,
            dry_run=dry_run,
            populated=is_populated,
            verified_modules=verified,
            missing_modules=missing,
            entrypoint_hint=spec.entrypoint_hint,
            gate_reason=decision.reason,
            payload=payload,
        )
