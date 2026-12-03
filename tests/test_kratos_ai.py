"""Unit tests verifying catalog completeness, low-RAM lazy loading, safety gates, and end-to-end orchestration."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from kratos_ai.catalog import REPO_CATALOG, catalog_by_name  # noqa: E402
from kratos_ai.config import SafetyConfig, SystemConfig  # noqa: E402
from kratos_ai.evolution.engine import EvolutionEngine  # noqa: E402
from kratos_ai.memory.hub import CollectiveMemoryHub, MemoryRecord  # noqa: E402
from kratos_ai.models.router import ModelRouter  # noqa: E402
from kratos_ai.registry import RepoRegistry  # noqa: E402
from kratos_ai.runtime.orchestrator import KratosOrchestrator  # noqa: E402
from kratos_ai.safety.hitl import HITLGate  # noqa: E402
from kratos_ai.workspace.contract import AgentWorkspace  # noqa: E402


class TestKratosAllInOne(unittest.TestCase):
    def test_catalog_covers_all_43_repos(self) -> None:
        self.assertEqual(len(REPO_CATALOG), 43)
        by_name = catalog_by_name()
        self.assertEqual(sum(1 for r in by_name.values() if r.group == "Kratos"), 20)
        self.assertEqual(sum(1 for r in by_name.values() if r.group == "All-in-One"), 23)

    def test_lazy_imports_avoid_heavy_frameworks_at_startup(self) -> None:
        for heavy in ("torch", "transformers", "ray", "rclpy", "mavsdk"):
            self.assertNotIn(heavy, sys.modules)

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
                report = orch.run_mission("Recon ridge sector", provider="dry_run")
                self.assertEqual(report.model_provider, "dry_run")
                self.assertGreaterEqual(report.trajectory_id, 1)
                self.assertTrue(report.actuation["executed"])

                recalled = hub.recall("battery sector")
                self.assertGreaterEqual(len(recalled), 1)

                evo = EvolutionEngine(cfg.budget, registry, ws, hub, gate)
                plan = evo.run_cycle("skills", dry_run=True)
                self.assertTrue(plan.gate_allowed)
                self.assertEqual(plan.crystallized_skill, "mission_loop")
                self.assertTrue((ws.skills_dir / "mission_loop" / "SKILL.md").is_file())
            finally:
                hub.close()


if __name__ == "__main__":
    unittest.main()
