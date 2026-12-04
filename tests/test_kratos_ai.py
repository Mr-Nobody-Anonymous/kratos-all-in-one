"""Unit tests verifying 43-repo tool coverage, module inspection, MCP server, low-RAM lazy loading, and AI orchestration."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from kratos_ai.catalog import REPO_CATALOG, catalog_by_name, catalog_by_tool  # noqa: E402
from kratos_ai.config import SafetyConfig, SystemConfig  # noqa: E402
from kratos_ai.evolution.engine import EvolutionEngine  # noqa: E402
from kratos_ai.memory.hub import CollectiveMemoryHub, MemoryRecord  # noqa: E402
from kratos_ai.models.router import ModelRouter  # noqa: E402
from kratos_ai.registry import RepoRegistry  # noqa: E402
from kratos_ai.runtime.orchestrator import KratosOrchestrator  # noqa: E402
from kratos_ai.safety.hitl import HITLGate  # noqa: E402
from kratos_ai.tools.mcp_server import KratosMCPServer  # noqa: E402
from kratos_ai.tools.registry import UnifiedToolRegistry  # noqa: E402
from kratos_ai.workspace.contract import AgentWorkspace  # noqa: E402


class TestKratosAllInOne(unittest.TestCase):
    def test_catalog_covers_all_43_repos_with_unique_tools(self) -> None:
        self.assertEqual(len(REPO_CATALOG), 43)
        by_name = catalog_by_name()
        by_tool = catalog_by_tool()
        self.assertEqual(len(by_name), 43)
        self.assertEqual(len(by_tool), 43)
        self.assertEqual(sum(1 for r in by_name.values() if r.group == "Kratos"), 20)
        self.assertEqual(sum(1 for r in by_name.values() if r.group == "All-in-One"), 23)
        for spec in REPO_CATALOG:
            self.assertTrue(len(spec.source_modules) >= 1)
            self.assertTrue(bool(spec.entrypoint_hint))

    def test_lazy_imports_avoid_heavy_frameworks_at_startup(self) -> None:
        for heavy in ("torch", "transformers", "ray", "rclpy", "mavsdk"):
            self.assertNotIn(heavy, sys.modules)

    def test_all_43_repo_tools_invoke_and_enforce_safety(self) -> None:
        cfg = SystemConfig.from_file(ROOT / "config" / "system.low_ram.json")
        registry = RepoRegistry(ROOT)
        tool_reg = UnifiedToolRegistry(registry, HITLGate(cfg.safety), cfg.budget)
        self.assertEqual(len(tool_reg.export_mcp_tools()), 43)
        self.assertEqual(len(tool_reg.export_openai_tools()), 43)

        for spec in REPO_CATALOG:
            res = tool_reg.invoke(spec.tool_name, action="inspect", dry_run=True)
            if spec.name == "gpt4free":
                self.assertFalse(res.ok)
            else:
                self.assertTrue(res.ok, msg=f"{spec.tool_name} failed: {res.gate_reason}")
                self.assertIn("assets", res.payload)
                self.assertIn("inspector", res.payload["assets"])

        # Verify live invocation enforces HITL gates on both kinetic and self-modifying tools
        live_reg = UnifiedToolRegistry(
            registry,
            HITLGate(SafetyConfig(simulation_only=False, require_hitl_for_kinetic=True, require_hitl_for_self_modify=True)),
            cfg.budget,
        )
        self.assertFalse(live_reg.invoke("px4_autopilot", action="execute", dry_run=False).ok)
        self.assertFalse(live_reg.invoke("openevolve_code_search", action="execute", dry_run=False).ok)

    def test_hitl_gate_blocks_kinetic_in_live_mode_and_clamps_motion(self) -> None:
        live_gate = HITLGate(SafetyConfig(simulation_only=False, require_hitl_for_kinetic=True))
        blocked = live_gate.evaluate("takeoff", {"velocity_mps": 12.0, "altitude_delta_m": 15.0})
        self.assertFalse(blocked.allowed)
        self.assertEqual(blocked.clamped_params["velocity_mps"], 2.0)
        self.assertEqual(blocked.clamped_params["altitude_delta_m"], 3.0)

        approved_gate = HITLGate(SafetyConfig(simulation_only=False, require_hitl_for_kinetic=True), approver=lambda _a, _p: True)
        self.assertTrue(approved_gate.evaluate("takeoff", {}).allowed)

    def test_unofficial_model_provider_blocked_by_default(self) -> None:
        cfg = SystemConfig.from_file(ROOT / "config" / "system.low_ram.json")
        router = ModelRouter(cfg.models, cfg.budget)
        with self.assertRaises(PermissionError):
            router.select_backend("gpt4free")

    def test_mcp_server_lists_and_calls_tools(self) -> None:
        server = KratosMCPServer(ROOT)
        listed = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertIsNotNone(listed)
        tools = listed["result"]["tools"]
        self.assertEqual(len(tools), 48)  # 43 repo tools + 5 orchestrator/C2/knowledge tools

        called = server.handle_request({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "hermes_runtime", "arguments": {"action": "inspect", "dry_run": True}},
        })
        self.assertIn("hermes-agent", called["result"]["content"][0]["text"])

        cop_resp = server.handle_request({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "kratos_build_cop", "arguments": {"scenario": "default_scenario"}},
        })
        self.assertIn("panopticon", str(cop_resp["result"]["content"][0]["text"]).lower())

    def test_end_to_end_mission_and_skill_crystallization(self) -> None:
        cfg = SystemConfig.from_file(ROOT / "config" / "system.low_ram.json")
        registry = RepoRegistry(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            ws = AgentWorkspace(Path(tmp) / "workspace")
            ws.ensure_layout()
            (ws.prompts_dir / "system.md").write_text("Test prompt", encoding="utf-8")
            ws.write_skill("mavsdk_flight", "Flight skill", "1. Takeoff safely.")

            hub = CollectiveMemoryHub(ws.memory_dir / "collective.db", cache_limit=cfg.budget.max_memory_cache_items)
            try:
                hub.add_memory(MemoryRecord(kind="pattern", content="Scout sector before low battery RTB", tags=("recon",), importance=0.9))
                gate = HITLGate(cfg.safety, approver=lambda _a, _p: True)
                orch = KratosOrchestrator(cfg, registry, ws, hub, gate)
                report = orch.run_mission("Recon ridge drone sector", provider="dry_run")
                self.assertEqual(report.model_provider, "dry_run")
                self.assertIn("mavsdk_drone_agent", report.selected_tools)
                self.assertGreaterEqual(len(report.tool_dispatches), 5)
                self.assertGreaterEqual(report.trajectory_id, 1)
                self.assertTrue(report.actuation["executed"])
                self.assertIn("threat_assessment", report.coalition_plan)
                self.assertIn("smart_llm_team", report.coalition_plan)
                if registry.resolve("panopticon").populated:
                    self.assertTrue(report.sim_eval["panopticon_cop"]["loaded"])
                if registry.resolve("SMART-LLM").populated:
                    self.assertTrue(report.coalition_plan["smart_llm_team"]["loaded_from_repo"])

                recalled = hub.recall("battery sector")
                self.assertGreaterEqual(len(recalled), 1)

                evo = EvolutionEngine(cfg.budget, registry, ws, hub, gate)
                plan = evo.run_cycle("skills", dry_run=True)
                self.assertTrue(plan.gate_allowed)
                self.assertEqual(plan.crystallized_skill, "mission_loop")
                self.assertTrue((ws.skills_dir / "mission_loop" / "SKILL.md").is_file())
                self.assertIn("ultron", plan.inspected_assets)
            finally:
                hub.close()


if __name__ == "__main__":
    unittest.main()
