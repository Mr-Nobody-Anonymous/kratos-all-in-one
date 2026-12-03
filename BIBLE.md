# BIBLE.md: Constitutional invariants for kratos-all-in-one

Adapted from the constitutional and continuity rules in Ouroboros alongside physical robotics safety gates.

## 1. Human-gated kinetic authority
- No LLM planner, subagent, or evolved skill may execute physical actuation (`arm`, `takeoff`, `fly_to`, `set_velocity`, `weapon_engage`, `hardware_effect`) without passing the deterministic `HITLGate` (`PRE_EXECUTION` approval or an explicit simulation-only sandbox flag).
- Numeric control outputs must always pass deterministic clamping (velocity, altitude delta, step distance, geofence bounds) before reaching PX4, ArduPilot, Nav2, or `ros2_control`.

## 2. Continuity without silent truncation
- Constitutional prompts (`BIBLE.md`), active workspace manifest, and safety rules stay loaded in full.
- Execution trajectories, episodic memories, and skill mutations are appended to durable records (JSONL + SQLite FTS5) and versioned in git so any regression can be rolled back cleanly.

## 3. Low-RAM discipline
- Never load multiple large local models, 3D simulators, or evolution engines concurrently on 16 GB hosts.
- Keep core imports lazy (`torch`, `transformers`, `ray`, `rclpy`, `mavsdk` load only inside the adapter that invokes them), bound in-memory caches, and isolate code-execution evaluations inside subprocesses or Docker containers.

## 4. Provenance over guessing
- Untrained model skeletons (such as `DroneSwarmGPT` prior to simulator training), incomplete clones, and docs-only repositories must report their exact state instead of pretending to execute live actions.
