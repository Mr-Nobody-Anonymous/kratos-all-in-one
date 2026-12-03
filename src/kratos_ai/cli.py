"""Command-line entrypoint for kratos-all-in-one."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .catalog import REPO_CATALOG, catalog_by_plane
from .config import SystemConfig
from .evolution.engine import EvolutionEngine
from .memory.hub import CollectiveMemoryHub
from .registry import RepoRegistry
from .runtime.orchestrator import KratosOrchestrator
from .safety.hitl import HITLGate
from .workspace.contract import AgentWorkspace


def _default_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_config(root: Path, config_path: str | None) -> SystemConfig:
    path = Path(config_path) if config_path else root / "config" / "system.low_ram.json"
    return SystemConfig.from_file(path) if path.is_file() else SystemConfig()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kratos-ai", description="Low-RAM Kratos + All-in-One unified AI CLI")
    parser.add_argument("--config", help="Path to JSON system config", default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show disk, RAM profile, and resolved local repository counts")
    sub.add_parser("catalog", help="List all 43 cataloged repositories grouped by architecture plane")

    plan_p = sub.add_parser("plan", help="Run a low-RAM dry-run mission through the 5-plane pipeline")
    plan_p.add_argument("--mission", required=True, help="Mission instruction")
    plan_p.add_argument("--provider", default="dry_run", help="Model provider (dry_run or ollama)")

    evo_p = sub.add_parser("evolve", help="Plan or run one sequential offline evolution cycle")
    evo_p.add_argument("--target", choices=["prompts", "code", "skills", "harness_weights", "policy_weights"], default="skills")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = _default_root()
    cfg = _load_config(root, args.config)
    registry = RepoRegistry(root)

    if args.command == "status":
        out = {
            "profile": cfg.budget.profile,
            "simulation_only": cfg.safety.simulation_only,
            "registry": registry.system_summary(),
        }
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "catalog":
        grouped = {
            plane: [{"name": r.name, "group": r.group, "footprint": r.footprint, "caveat": r.caveat} for r in specs]
            for plane, specs in catalog_by_plane().items()
        }
        print(json.dumps({"total": len(REPO_CATALOG), "planes": grouped}, indent=2))
        return 0

    workspace = AgentWorkspace(root / cfg.workspace_dir)
    workspace.ensure_layout()
    hub = CollectiveMemoryHub(workspace.memory_dir / "collective.db", cache_limit=cfg.budget.max_memory_cache_items)
    try:
        gate = HITLGate(cfg.safety)
        if args.command == "plan":
            orch = KratosOrchestrator(cfg, registry, workspace, hub, gate)
            report = orch.run_mission(args.mission, provider=args.provider)
            print(json.dumps({
                "mission": report.mission,
                "provider": report.model_provider,
                "loaded_skills": report.loaded_skills,
                "recalled_memories": report.recalled_memories,
                "coalition_plan": report.coalition_plan,
                "sim_eval": report.sim_eval,
                "actuation": report.actuation,
                "trajectory_id": report.trajectory_id,
            }, indent=2))
            return 0

        if args.command == "evolve":
            engine = EvolutionEngine(cfg.budget, registry, workspace, hub, gate)
            plan = engine.run_cycle(args.target, dry_run=True)
            print(json.dumps({
                "target": plan.target,
                "selected_repos": plan.selected_repos,
                "populated_repos": plan.populated_repos,
                "gate_allowed": plan.gate_allowed,
                "gate_reason": plan.gate_reason,
                "crystallized_skill": plan.crystallized_skill,
            }, indent=2))
            return 0
    finally:
        hub.close()
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
