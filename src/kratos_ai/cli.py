"""Command-line entrypoint for kratos-all-in-one."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .c2 import PanopticonCOPParser
from .catalog import REPO_CATALOG, catalog_by_plane
from .config import SystemConfig
from .evolution.engine import EvolutionEngine
from .knowledge import KnowledgeSeeder
from .memory.hub import CollectiveMemoryHub
from .registry import RepoRegistry
from .runtime.orchestrator import KratosOrchestrator
from .safety.hitl import HITLGate
from .tools.mcp_server import KratosMCPServer
from .tools.registry import UnifiedToolRegistry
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
    sub.add_parser("tools", help="List all 43 callable repository tools and their source modules")
    sub.add_parser("bootstrap", help="Seed CollectiveMemoryHub & workspace from superpowers, voyager, ouroboros, and ultron")
    sub.add_parser("mcp", help="Start the stdio JSON-RPC MCP server exposing all 43 repo tools + AI actions")

    cop_p = sub.add_parser("cop", help="Build a Panopticon BLADE Common Operating Picture")
    cop_p.add_argument("--scenario", default="default_scenario", help="Panopticon scenario name")

    invoke_p = sub.add_parser("invoke", help="Invoke any of the 43 cloned repository tools through HITLGate")
    invoke_p.add_argument("--tool", required=True, help="Tool name from `kratos-ai tools`")
    invoke_p.add_argument("--action", default="inspect", help="Action to execute")
    invoke_p.add_argument("--args", default="{}", help="JSON object of optional tool parameters")

    plan_p = sub.add_parser("plan", help="Run a low-RAM dry-run mission through the 6-plane pipeline")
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
    gate = HITLGate(cfg.safety)

    if args.command == "status":
        print(json.dumps({
            "profile": cfg.budget.profile,
            "simulation_only": cfg.safety.simulation_only,
            "registry": registry.system_summary(),
        }, indent=2))
        return 0

    if args.command == "catalog":
        grouped = {
            plane: [
                {
                    "name": r.name,
                    "tool_name": r.tool_name,
                    "group": r.group,
                    "footprint": r.footprint,
                    "source_modules": list(r.source_modules),
                    "caveat": r.caveat,
                }
                for r in specs
            ]
            for plane, specs in catalog_by_plane().items()
        }
        print(json.dumps({"total": len(REPO_CATALOG), "planes": grouped}, indent=2))
        return 0

    if args.command == "tools":
        tool_reg = UnifiedToolRegistry(registry, gate, cfg.budget)
        print(json.dumps({"count": len(REPO_CATALOG), "tools": tool_reg.export_mcp_tools()}, indent=2))
        return 0

    if args.command == "invoke":
        tool_reg = UnifiedToolRegistry(registry, gate, cfg.budget)
        parsed_params = json.loads(args.args)
        result = tool_reg.invoke(args.tool, action=args.action, params=parsed_params, dry_run=True)
        print(json.dumps(asdict(result), indent=2))
        return 0 if result.ok else 2

    if args.command == "cop":
        print(json.dumps(PanopticonCOPParser().parse(registry.resolve("panopticon").local_path, scenario=args.scenario), indent=2))
        return 0

    if args.command == "mcp":
        KratosMCPServer(root, Path(args.config) if args.config else None).serve_stdio()
        return 0

    workspace = AgentWorkspace(root / cfg.workspace_dir)
    workspace.ensure_layout()
    hub = CollectiveMemoryHub(workspace.memory_dir / "collective.db", cache_limit=cfg.budget.max_memory_cache_items)
    try:
        if args.command == "bootstrap":
            print(json.dumps(KnowledgeSeeder(registry).seed(hub, workspace), indent=2))
            return 0

        if args.command == "plan":
            orch = KratosOrchestrator(cfg, registry, workspace, hub, gate)
            report = orch.run_mission(args.mission, provider=args.provider)
            print(json.dumps(asdict(report), indent=2))
            return 0

        if args.command == "evolve":
            engine = EvolutionEngine(cfg.budget, registry, workspace, hub, gate)
            plan = engine.run_cycle(args.target, dry_run=True)
            print(json.dumps(asdict(plan), indent=2))
            return 0
    finally:
        hub.close()
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
