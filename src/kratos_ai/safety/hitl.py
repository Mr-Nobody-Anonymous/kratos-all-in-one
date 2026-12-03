"""Deterministic safety and human-in-the-loop gates (EvoAgentX + Ouroboros + DroneSwarmGPT)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ..config import SafetyConfig

KINETIC_ACTIONS = frozenset({
    "arm",
    "takeoff",
    "land",
    "fly_to",
    "set_velocity",
    "circle_a_point",
    "follow_me",
    "weapon_engage",
    "hardware_effect",
})

SELF_MODIFY_ACTIONS = frozenset({"edit_code", "mutate_skill", "update_weights", "modify_bible"})


@dataclass(frozen=True, slots=True)
class GateDecision:
    """Audit record returned before any action executes."""

    allowed: bool
    reason: str
    clamped_params: dict[str, float]


class HITLGate:
    """Enforces PRE_EXECUTION approval and numeric safety bounds."""

    def __init__(
        self,
        config: SafetyConfig,
        approver: Callable[[str, dict[str, object]], bool] | None = None,
    ) -> None:
        self.config = config
        self.approver = approver

    def clamp_motion(self, params: dict[str, object]) -> dict[str, float]:
        """Clamp velocity, altitude delta, and step distance to safe limits."""
        clamped: dict[str, float] = {}
        if "velocity_mps" in params:
            v = float(params["velocity_mps"])
            clamped["velocity_mps"] = max(-self.config.max_velocity_mps, min(self.config.max_velocity_mps, v))
        if "altitude_delta_m" in params:
            dz = float(params["altitude_delta_m"])
            clamped["altitude_delta_m"] = max(-self.config.max_altitude_delta_m, min(self.config.max_altitude_delta_m, dz))
        if "step_distance_m" in params:
            d = float(params["step_distance_m"])
            clamped["step_distance_m"] = max(0.0, min(self.config.max_position_step_m, d))
        return clamped

    def evaluate(self, action: str, params: dict[str, object] | None = None) -> GateDecision:
        params = params or {}
        clamped = self.clamp_motion(params)

        if action in KINETIC_ACTIONS and not self.config.simulation_only and self.config.require_hitl_for_kinetic:
            approved = self.approver(action, params) if self.approver else False
            if not approved:
                return GateDecision(
                    allowed=False,
                    reason=f"Blocked kinetic action '{action}': physical actuation requires explicit HITL approval.",
                    clamped_params=clamped,
                )

        if action in SELF_MODIFY_ACTIONS and self.config.require_hitl_for_self_modify:
            approved = self.approver(action, params) if self.approver else False
            if not approved:
                return GateDecision(
                    allowed=False,
                    reason=f"Blocked self-modification '{action}': requires explicit HITL or benchmark review gate.",
                    clamped_params=clamped,
                )

        mode = "simulation_only" if self.config.simulation_only else "approved"
        return GateDecision(allowed=True, reason=f"Allowed ({mode})", clamped_params=clamped)
