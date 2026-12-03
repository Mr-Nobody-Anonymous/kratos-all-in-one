"""Lazy Plane 0 and Plane 3 embodied adapters bridging Kratos robotics repositories.

Heavy robotics SDKs (`mavsdk`, `pymavlink`, `rclpy`, `torch`) are never imported at module load
so 16 GB RAM hosts stay fast when only planning, simulating, or running tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..registry import RepoRegistry
from ..safety.hitl import HITLGate


@dataclass(frozen=True, slots=True)
class EmbodiedCommandResult:
    """Normalized execution result from any air, ground, or swarm adapter."""

    adapter: str
    action: str
    executed: bool
    simulated: bool
    details: dict[str, Any]


class PX4MavsdkAdapter:
    """Wraps PX4-Autopilot + embodied-drone-agents MAVSDK skills behind HITLGate."""

    def __init__(self, registry: RepoRegistry, gate: HITLGate) -> None:
        self.registry = registry
        self.gate = gate

    def available_skills(self) -> list[str]:
        return [
            "takeoff",
            "land",
            "fly_to_coordinates",
            "circle_a_point",
            "follow_me",
            "return_to_launch",
            "rotate_to_yaw",
            "hover_at_location",
        ]

    def dispatch(self, action: str, params: dict[str, Any] | None = None) -> EmbodiedCommandResult:
        params = params or {}
        decision = self.gate.evaluate(action, params)
        if not decision.allowed:
            return EmbodiedCommandResult("PX4MavsdkAdapter", action, False, self.gate.config.simulation_only, {"reason": decision.reason})
        repo = self.registry.resolve("embodied-drone-agents")
        return EmbodiedCommandResult(
            adapter="PX4MavsdkAdapter",
            action=action,
            executed=True,
            simulated=self.gate.config.simulation_only,
            details={
                "clamped_params": decision.clamped_params,
                "source_repo_populated": repo.populated,
                "px4_repo_populated": self.registry.resolve("PX4-Autopilot").populated,
            },
        )


class ArduPilotAdapter:
    """Bridge for ArduPilot SITL and ardupilot_gazebo worlds."""

    def __init__(self, registry: RepoRegistry, gate: HITLGate) -> None:
        self.registry = registry
        self.gate = gate

    def status(self) -> dict[str, object]:
        return {
            "ardupilot": self.registry.resolve("ardupilot").populated,
            "ardupilot_gazebo": self.registry.resolve("ardupilot_gazebo").populated,
        }


class AirSimAdapter:
    """Lazy Unreal/Unity AirSim client adapter."""

    def __init__(self, registry: RepoRegistry) -> None:
        self.registry = registry

    def status(self) -> dict[str, object]:
        return {"airsim_repo": self.registry.resolve("AirSim").populated}


class Ros2NavAdapter:
    """Unifies ros2_control, navigation2, linorobot2, rbot, and ROS 2 waypoint planning."""

    def __init__(self, registry: RepoRegistry, gate: HITLGate) -> None:
        self.registry = registry
        self.gate = gate

    def send_waypoint(self, x: float, y: float, yaw: float = 0.0) -> EmbodiedCommandResult:
        decision = self.gate.evaluate("fly_to", {"step_distance_m": (x * x + y * y) ** 0.5})
        if not decision.allowed:
            return EmbodiedCommandResult("Ros2NavAdapter", "send_waypoint", False, self.gate.config.simulation_only, {"reason": decision.reason})
        return EmbodiedCommandResult(
            adapter="Ros2NavAdapter",
            action="send_waypoint",
            executed=True,
            simulated=self.gate.config.simulation_only,
            details={
                "goal": {"x": x, "y": y, "yaw": yaw},
                "nav2_populated": self.registry.resolve("navigation2").populated,
                "rbot_populated": self.registry.resolve("rbot").populated,
                "ros2_control_populated": self.registry.resolve("ros2_control").populated,
            },
        )


class SwarmStrategistAdapter:
    """Combines multi-agentic-drone world model, SMART-LLM coalitions, and DroneSwarmGPT hook."""

    def __init__(self, registry: RepoRegistry) -> None:
        self.registry = registry

    def plan_coalition(
        self,
        goal: str,
        drones: list[dict[str, Any]],
        known_threats: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Assign cautious/avoid/direct strategies using battery and threat awareness."""
        known_threats = known_threats or []
        assignments = []
        for drone in drones:
            battery = float(drone.get("battery", 100.0))
            if battery < 25.0:
                strategy = "RETURN_TO_BASE"
            elif known_threats:
                strategy = "AVOID_THREATS"
            else:
                strategy = "DIRECT"
            assignments.append({"drone_id": drone.get("id", "unknown"), "strategy": strategy, "battery": battery})
        return {
            "goal": goal,
            "assignments": assignments,
            "neural_head_ready": False,
            "neural_head_note": "DroneSwarmGPT weights are untrained; train via deep-neuroevolution/ray before inference.",
            "smart_llm_populated": self.registry.resolve("SMART-LLM").populated,
            "multi_agentic_drone_populated": self.registry.resolve("multi-agentic-drone").populated,
        }


class MSxBridgeStub:
    """Documents the external 2K-GH/GDx and 2K-GH/Jx hardware endpoints referenced by MSx."""

    def __init__(self, registry: RepoRegistry) -> None:
        self.registry = registry

    def describe(self) -> dict[str, object]:
        return {
            "msx_docs_populated": self.registry.resolve("MSx").populated,
            "external_firmware_repos": ["https://github.com/2K-GH/GDx", "https://github.com/2K-GH/Jx"],
            "status": "docs_only_requires_external_firmware",
        }
