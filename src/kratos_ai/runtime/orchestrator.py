"""Plane 3 and 4 orchestrator uniting hermes-agent turn loops, EvoAgentX DAGs, tools, and HITL gates."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from ..c2 import GridThreatPlanner, MavsdkSkillCatalog, PanopticonCOPParser, SmartLLMCoalitionPlanner
from ..config import SystemConfig
from ..embodied.adapters import PX4MavsdkAdapter, Ros2NavAdapter, SwarmStrategistAdapter
from ..knowledge import KnowledgeSeeder
from ..memory.hub import CollectiveMemoryHub, MemoryRecord, StrategyGene
from ..models.router import ModelRouter
from ..registry import RepoRegistry
from ..safety.hitl import HITLGate
from ..sim.environments import PanopticonBladeAdapter, RayClusterAdapter
from ..tools.registry import UnifiedToolRegistry
from ..workspace.contract import AgentWorkspace


@dataclass(frozen=True, slots=True)
class MissionReport:
    """Structured trajectory summary emitted at the end of a mission."""

    mission: str
    model_provider: str
    recalled_memories: int
    loaded_skills: int
    selected_tools: list[str]
    tool_dispatches: list[dict[str, Any]]
    coalition_plan: dict[str, Any]
    sim_eval: dict[str, Any]
    actuation: dict[str, Any]
    trajectory_id: int


class KratosOrchestrator:
    """Coordinates recall, planning, safety gating, tool dispatch, execution, and trajectory capture."""

    def __init__(
        self,
        config: SystemConfig,
        registry: RepoRegistry,
        workspace: AgentWorkspace,
        memory_hub: CollectiveMemoryHub,
        gate: HITLGate | None = None,
    ) -> None:
        self.config = config
        self.registry = registry
        self.workspace = workspace
        self.memory_hub = memory_hub
        self.gate = gate or HITLGate(config.safety)
        self.router = ModelRouter(config.models, config.budget)
        self.tool_registry = UnifiedToolRegistry(registry, self.gate, config.budget)
        self.px4 = PX4MavsdkAdapter(registry, self.gate)
        self.ros2 = Ros2NavAdapter(registry, self.gate)
        self.swarm = SwarmStrategistAdapter(registry)
        self.panopticon = PanopticonBladeAdapter(registry)
        self.ray = RayClusterAdapter(registry, config.budget)
        self.cop_parser = PanopticonCOPParser()
        self.smart_llm = SmartLLMCoalitionPlanner()
        self.mavsdk_catalog = MavsdkSkillCatalog()
        self.seeder = KnowledgeSeeder(registry)

    def run_mission(
        self,
        mission: str,
        drones: list[dict[str, Any]] | None = None,
        provider: str = "dry_run",
        scenario: str = "default_scenario",
    ) -> MissionReport:
        drones = drones or [
            {"id": "drone-1", "battery": 85.0, "x": 10.0, "y": 10.0, "target_x": 31.0, "target_y": 29.0},
            {"id": "drone-2", "battery": 20.0, "x": 12.0, "y": 14.0, "target_x": 45.0, "target_y": 40.0},
        ]
        skills = self.workspace.load_skills()
        if not skills:
            self.seeder.seed(self.memory_hub, self.workspace)
            skills = self.workspace.load_skills()
        system_prompt = self.workspace.load_system_prompt()
        recalled = self.memory_hub.recall(mission, limit=5)

        selected_tools = self.tool_registry.select_for_mission(mission)
        tool_dispatches = [
            asdict(self.tool_registry.invoke(tname, action="plan", params={"mission": mission}, dry_run=True))
            for tname in selected_tools
        ]

        model_reply = self.router.generate(
            prompt=f"Mission: {mission}\nSkills: {[s.name for s in skills]}\nTools: {selected_tools}\nRecalled: {len(recalled)}",
            system_prompt=system_prompt,
            provider=provider,
        )
        coalition = self.swarm.plan_coalition(goal=mission, drones=drones)
        threat_assessment = GridThreatPlanner.assess(drones=drones)
        smart_team = self.smart_llm.allocate_coalition(mission, self.registry.resolve("SMART-LLM").local_path)
        mavsdk_skills = [s["skill"] for s in self.mavsdk_catalog.extract(self.registry.resolve("embodied-drone-agents").local_path)]
        coalition["threat_assessment"] = threat_assessment
        coalition["smart_llm_team"] = smart_team
        coalition["mavsdk_skills"] = mavsdk_skills

        sim_eval = self.panopticon.run_dry_episode(scenario)
        cop = self.cop_parser.parse(self.registry.resolve("panopticon").local_path, scenario=scenario)
        actuation = self.px4.dispatch("takeoff", {"altitude_delta_m": 2.5, "velocity_mps": 1.5})

        payload = {
            "mission": mission,
            "model_response": model_reply.content,
            "execution_mode": self.ray.execution_mode(),
            "selected_tools": selected_tools,
            "coalition": coalition,
            "sim_eval": {"score": sim_eval.score, "summary": sim_eval.summary},
            "actuation": {"executed": actuation.executed, "simulated": actuation.simulated},
        }
        traj_id = self.memory_hub.record_trajectory(
            mission=mission,
            outcome="success" if actuation.executed else "blocked_by_hitl",
            score=sim_eval.score if actuation.executed else 0.0,
            payload=payload,
        )
        self.memory_hub.add_memory(
            MemoryRecord(
                kind="pattern",
                content=f"Mission '{mission}' routed via {model_reply.provider} ({self.ray.execution_mode()})",
                tags=("mission", "orchestrator"),
                importance=0.6,
            )
        )
        self.memory_hub.upsert_gene(
            StrategyGene(
                gene_id="gene_safe_sim_first",
                trigger_pattern="embodied_mission",
                action_template="recall -> select_tools -> coalition -> sim_eval -> hitl_gate -> actuate",
                success_count=1 if actuation.executed else 0,
                failure_count=0 if actuation.executed else 1,
            )
        )
        self.workspace.append_episodic({"trajectory_id": traj_id, "mission": mission, "outcome": payload["actuation"]})

        return MissionReport(
            mission=mission,
            model_provider=model_reply.provider,
            recalled_memories=len(recalled),
            loaded_skills=len(skills),
            selected_tools=selected_tools,
            tool_dispatches=tool_dispatches,
            coalition_plan=coalition,
            sim_eval={
                "environment": sim_eval.environment,
                "score": sim_eval.score,
                "summary": sim_eval.summary,
                "panopticon_cop": {
                    "loaded": cop.get("loaded", False),
                    "scenario_name": cop.get("scenario_name"),
                    "counts": cop.get("counts", {}),
                    "blade_actions_sample": cop.get("blade_actions_sample", []),
                },
            },
            actuation={"executed": actuation.executed, "simulated": actuation.simulated, "details": actuation.details},
            trajectory_id=traj_id,
        )
