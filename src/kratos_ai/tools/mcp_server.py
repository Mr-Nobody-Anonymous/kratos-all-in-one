"""Stdio MCP server exposing all 43 Kratos + All-in-One repos and AI orchestrator tools."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import Any

from ..c2 import PanopticonCOPParser
from ..config import SystemConfig
from ..evolution.engine import EvolutionEngine
from ..knowledge import KnowledgeSeeder
from ..memory.hub import CollectiveMemoryHub
from ..registry import RepoRegistry
from ..runtime.orchestrator import KratosOrchestrator
from ..safety.hitl import HITLGate
from ..workspace.contract import AgentWorkspace
from .registry import UnifiedToolRegistry


class KratosMCPServer:
    """Minimal JSON-RPC 2.0 MCP server using Python stdlib only."""

    def __init__(self, root: Path, config_path: Path | None = None) -> None:
        self.root = root
        cfg_file = config_path or (root / "config" / "system.low_ram.json")
        self.config = SystemConfig.from_file(cfg_file) if cfg_file.is_file() else SystemConfig()
        self.registry = RepoRegistry(root)
        self.gate = HITLGate(self.config.safety)
        self.tools = UnifiedToolRegistry(self.registry, self.gate, self.config.budget)

    def all_tools(self) -> list[dict[str, Any]]:
        orchestrator_tools = [
            {
                "name": "kratos_plan_mission",
                "description": "Run the 6-plane AI orchestrator (recall, coalition, sim eval, HITL gate, tool dispatch, trajectory).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "mission": {"type": "string"},
                        "provider": {"type": "string", "default": "dry_run"},
                    },
                    "required": ["mission"],
                },
            },
            {
                "name": "kratos_evolve_cycle",
                "description": "Run one sequential offline evolution cycle (prompts, code, skills, harness_weights, policy_weights).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "target": {"type": "string", "default": "skills"},
                    },
                    "required": [],
                },
            },
            {
                "name": "kratos_recall_memory",
                "description": "Search collective FTS5 memories across past trajectories.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "limit": {"type": "integer", "default": 5},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "kratos_build_cop",
                "description": "Build a Common Operating Picture from Panopticon BLADE scenarios.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"scenario": {"type": "string", "default": "default_scenario"}},
                },
            },
            {
                "name": "kratos_bootstrap_knowledge",
                "description": "Seed CollectiveMemoryHub & workspace from superpowers, voyager, ouroboros, and ultron repos.",
                "inputSchema": {"type": "object", "properties": {}},
            },
        ]
        return orchestrator_tools + self.tools.export_mcp_tools()

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        method = req.get("method")
        req_id = req.get("id")
        params = req.get("params") or {}

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "kratos-all-in-one", "version": "0.1.0"},
                    "capabilities": {"tools": {}},
                },
            }
        if method == "notifications/initialized":
            return None
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self.all_tools()}}
        if method == "tools/call":
            name = str(params.get("name", ""))
            args = dict(params.get("arguments") or {})
            result_obj = self._call_tool(name, args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(result_obj, indent=2)}]},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "kratos_build_cop":
            return PanopticonCOPParser().parse(self.registry.resolve("panopticon").local_path, scenario=str(args.get("scenario", "default_scenario")))
        if name in {"kratos_plan_mission", "kratos_evolve_cycle", "kratos_recall_memory", "kratos_bootstrap_knowledge"}:
            ws = AgentWorkspace(self.root / self.config.workspace_dir)
            ws.ensure_layout()
            hub = CollectiveMemoryHub(ws.memory_dir / "collective.db", cache_limit=self.config.budget.max_memory_cache_items)
            try:
                if name == "kratos_plan_mission":
                    orch = KratosOrchestrator(self.config, self.registry, ws, hub, self.gate)
                    return asdict(orch.run_mission(str(args["mission"]), provider=str(args.get("provider", "dry_run"))))
                if name == "kratos_evolve_cycle":
                    engine = EvolutionEngine(self.config.budget, self.registry, ws, hub, self.gate)
                    return asdict(engine.run_cycle(args.get("target", "skills"), dry_run=True))
                if name == "kratos_bootstrap_knowledge":
                    return KnowledgeSeeder(self.registry).seed(hub, ws)
                return {"results": hub.recall(str(args["query"]), limit=int(args.get("limit", 5)))}
            finally:
                hub.close()

        result = self.tools.invoke(
            tool_name=name,
            action=str(args.get("action", "inspect")),
            params=dict(args.get("params") or {}),
            dry_run=bool(args.get("dry_run", True)),
        )
        return asdict(result)

    def serve_stdio(self) -> None:
        for line in sys.stdin:
            raw = line.strip()
            if not raw:
                continue
            response = self.handle_request(json.loads(raw))
            if response is not None:
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
