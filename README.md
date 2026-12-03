# kratos-all-in-one

Unified, low-RAM AI architecture connecting the 20 robotics, drone, and wargaming repositories in [Kratos](https://github.com/Mr-Nobody-Anonymous/Kratos) with the 23 agent, inference, and self-evolution repositories in [All-in-One](https://github.com/Mr-Nobody-Anonymous/All-in-One).

## Architecture

Instead of merging 43 incompatible codebases (ROS 1, ROS 2 Jazzy, Python 3.8 to 3.12, C99, Go, Node.js, and C++) into one heavy runtime, `kratos-all-in-one` separates them into six decoupled planes connected through HTTP, MCP/RPC, ROS 2/MAVLink/Gymnasium, and a shared filesystem workspace:

| Plane | Responsibility | Integrated repositories |
|---|---|---|
| Plane 0: Control and hardware | Real-time flight and ground actuation | `PX4-Autopilot`, `ardupilot`, `ros2_control`, `navigation2`, `linorobot2`, `MSx` (docs pointing to `GDx`/`Jx`) |
| Plane 1: Simulation and evals | 3D physics, wargames, code sandboxes | `AirSim`, `ardupilot_gazebo`, `rbot`, `panopticon` (`BLADE`), `snowglobe`, `WargamesAI`, `WarAgent`, `intercode` |
| Plane 2: Model serving | OpenAI-compatible local inference | `ollama` (primary), `airllm` (low VRAM), `kimi-k3-in-c` (CPU C99), `gpt4free` (disabled by default) |
| Plane 3: Embodied and OS skills | Drone, rover, swarm, and coding/OS workers | `embodied-drone-agents`, `LLM-Based-mobile-robot-path-planning`, `multi-agentic-drone`, `SMART-LLM`, `DroneSwarmGPT` (neural head), `OpenHands`, `agent-zero`, `aider`, `devika` |
| Plane 4: Orchestration and safety | Persistent loop, DAGs, cluster compute, HITL | `hermes-agent`, `EvoAgentX`, `ouroboros`, `superpowers`, `SuperAGI`, `ray` |
| Plane 5: Memory and self-evolution | Workspace contract, hubs, offline optimizers | `a-evolve`, `ultron`, `voyager`, `generative_agents`, `evolver`, `textgrad`, `openevolve`, `sia`, `self_improving_coding_agent`, `deep-neuroevolution` |

## Low-RAM design (16 GB hosts)

- Zero heavy dependencies (`torch`, `transformers`, `ray`, `rclpy`, `mavsdk`) are imported at startup; adapters load lazily only when invoked.
- `config/system.low_ram.json` caps active local models and simulators at `1`, bounds SQLite/FTS5 memory caches, and enforces sequential evolution cycles.
- `RepoRegistry` resolves repos from `KRATOS_ROOT` / `ALL_IN_ONE_ROOT`, `external/Kratos` and `external/All-in-One` submodules, or existing Desktop clones without duplicating 7+ GB on disk.
- `HITLGate` enforces `PRE_EXECUTION` approval and numeric motion clamping before any physical actuation or self-modification.

## Quick start

```bash
# Run unit tests (pure Python 3.10+ stdlib, minimal RAM)
PYTHONPATH=src python -m unittest discover -s tests -v

# Inspect catalog and resolved local repos
PYTHONPATH=src python -m kratos_ai.cli status
PYTHONPATH=src python -m kratos_ai.cli catalog

# Run a dry-run mission through recall -> coalition -> sim eval -> HITL gate -> trajectory
PYTHONPATH=src python -m kratos_ai.cli plan --mission "Recon northern sector" --provider dry_run

# Run one sequential offline skill crystallization cycle
PYTHONPATH=src python -m kratos_ai.cli evolve --target skills
```

To initialize the linked submodule trees on a fresh machine selectively:

```bash
git submodule update --init external/Kratos external/All-in-One
cd external/Kratos && python scripts/init_selected.py wargame_sim
```
