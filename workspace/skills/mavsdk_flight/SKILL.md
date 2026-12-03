---
name: mavsdk_flight
description: Execute bounded PX4/MAVSDK flight primitives (takeoff, fly_to_coordinates, circle_a_point, return_to_launch) after HITL approval.
---

1. Verify `simulation_only` or explicit operator approval in `HITLGate`.
2. Clamp velocity (`<= 2.0 m/s`), altitude delta (`<= 3.0 m`), and step distance.
3. Dispatch MAVSDK command and log telemetry to episodic memory.
