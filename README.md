# kratos-all-in-one

Low-RAM, six-plane embodied multi-agent AI system integrating all 43 cloned repositories from [Kratos](https://github.com/Mr-Nobody-Anonymous/Kratos) (20 repositories) and [All-in-One](https://github.com/Mr-Nobody-Anonymous/All-in-One) (23 repositories). Every repository is exposed both as a structured callable tool (CLI + OpenAI function schema + stdio MCP server) and as a role inside the six-plane AI runtime and self-evolution loop.

## Architecture (six decoupled planes)

| Plane | Responsibility | Primary entrypoints in `src/kratos_ai` |
|---|---|---|
| `plane_0_control` | Deterministic flight, rover, and hardware actuation | `embodied/adapters.py`, `safety/hitl.py` |
| `plane_1_simulation` | 3D physics, Gymnasium wargames, and Docker code evals | `sim/environments.py` |
| `plane_2_models` | OpenAI-compatible local and low-VRAM model serving | `models/router.py` |
| `plane_3_runtime_embodied` | Drone, ground robot, swarm, OS, and coding tool workers | `embodied/adapters.py`, `tools/registry.py` |
| `plane_4_orchestration` | Persistent agent loop, DAGs, cluster compute, and HITL gates | `runtime/orchestrator.py`, `tools/mcp_server.py` |
| `plane_5_evolution_memory` | Filesystem workspace contract, FTS5 hubs, and sequential optimizers | `workspace/contract.py`, `memory/hub.py`, `evolution/engine.py` |

## All 43 cloned source repositories as tools and AI components

### Kratos repositories (20)

| Cloned repository | Tool name | AI plane | Source code modules used | Role in unified system |
|---|---|---|---|---|
| [PX4-Autopilot](https://github.com/PX4/PX4-Autopilot) | `px4_autopilot` | `plane_0_control` | `src`, `msg`, `srv`, `boards`, `launch`, `Tools` | uORB/DDS autopilot stack, flight controllers, and Gazebo SITL |
| [ardupilot](https://github.com/ArduPilot/ardupilot) | `ardupilot_sitl` | `plane_0_control` | `ArduCopter`, `ArduPlane`, `Rover`, `ArduSub`, `libraries`, `Tools` | ArduCopter, ArduPlane, Rover, ArduSub, AntennaTracker, and Blimp autopilot firmware/SITL |
| [ardupilot_gazebo](https://github.com/ArduPilot/ardupilot_gazebo) | `ardupilot_gazebo_sim` | `plane_1_simulation` | `src`, `include`, `models`, `worlds`, `config` | Gazebo Garden/Harmonic/Ionic/Jetty plugin, worlds, and vehicle models for ArduPilot SITL |
| [AirSim](https://github.com/microsoft/AirSim) | `airsim_sim` | `plane_1_simulation` | `AirLib`, `MavLinkCom`, `PythonClient`, `DroneServer`, `ros`, `ros2`, `Unreal`, `Unity` | Unreal/Unity simulator with AirLib, MavLinkCom, PythonClient, and ROS/ROS2 bridges |
| [ros2_control](https://github.com/ros-controls/ros2_control) | `ros2_control_hw` | `plane_0_control` | `controller_manager`, `hardware_interface`, `controller_interface`, `joint_limits`, `ros2controlcli` | ROS 2 hardware_interface, controller_manager, joint_limits, and transmission_interface |
| [navigation2](https://github.com/ros-navigation/navigation2) | `nav2_stack` | `plane_0_control` | `nav2_bt_navigator`, `nav2_planner`, `nav2_mppi_controller`, `nav2_costmap_2d`, `nav2_collision_monitor`, `nav2_simple_commander` | ROS 2 Nav2 planners, MPPI/DWB/RPP controllers, costmap_2d, BT navigator, and collision_monitor |
| [linorobot2](https://github.com/linorobot/linorobot2) | `linorobot2_amr` | `plane_0_control` | `linorobot2_base`, `linorobot2_bringup`, `linorobot2_description`, `linorobot2_gazebo`, `linorobot2_navigation` | ROS 2 Jazzy 2WD/4WD/Mecanum robot description, bringup, Gazebo, and Nav2 SLAM stack |
| [rbot](https://github.com/rlxai/rbot) | `rbot_amr_sim` | `plane_1_simulation` | `src`, `maps`, `scripts`, `docker`, `tests` | ROS 2 Jazzy and Gazebo Harmonic AMR simulation stack with maps and ros2_control |
| [embodied-drone-agents](https://github.com/EmergenceAI/embodied-drone-agents) | `mavsdk_drone_agent` | `plane_3_runtime_embodied` | `Agent-Drone/main.py`, `Agent-Drone/agent_d/drone_control_agent.py`, `Agent-Drone/agent_d/skills`, `InitialAgent-D` | AutoGen DroneControlAgent with MAVSDK skills (takeoff, fly_to, circle, follow_me, RTL) |
| [LLM-Based-mobile-robot-path-planning](https://github.com/DC1one/LLM-Based-mobile-robot-path-planning) | `llm_mobile_waypoint_planner` | `plane_3_runtime_embodied` | `turtlebot3_description`, `turtlebot3_simulations/turtlebot3_gazebo/scripts`, `turtlebot3_simulations/turtlebot3_gazebo/launch` | Ollama + voice-command waypoint planner (llm_path_planner.py, waypoint_executor.py) for TurtleBot3 (Legacy ROS 1 code; adapt llm_path_planner.py prompt/waypoint logic into ROS 2 Nav2.) |
| [multi-agentic-drone](https://github.com/yunyus/multi-agentic-drone) | `swarm_strategist_sim` | `plane_3_runtime_embodied` | `main.py`, `central_strategist.py`, `drone_agent.py`, `simulation_engine.py`, `grid.py`, `missile_system.py` | CentralStrategist + DroneAgent 2D grid sim with fog-of-war, battery, missiles, and HSS threats |
| [SMART-LLM](https://github.com/SMARTlab-Purdue/SMART-LLM) | `smart_llm_coalition` | `plane_3_runtime_embodied` | `scripts/run_llm.py`, `scripts/execute_plan.py`, `resources/robots.py`, `data` | Multi-robot LLM task decomposition, coalition formation, and task allocation in AI2-THOR |
| [DroneSwarmGPT](https://github.com/The-Swarm-Corporation/DroneSwarmGPT) | `droneswarm_neural_head` | `plane_3_runtime_embodied` | `drone_swarm_gpt/main.py`, `drone_swarm_gpt/multi_stream_encoder.py`, `example.py` | PyTorch MultiModalEncoder, DroneTransformer, and DroneController formation/clamp module (Untrained PyTorch model skeleton; train in sim before live use.) |
| [MSx](https://github.com/2K-GH/MSx) | `msx_hardware_bridge` | `plane_0_control` | `README.md`, `pictures` | 2.4GHz ECM hardware architecture overview referencing external ESP32-CAM/Arduino/nRF24L01+ repos (Docs-only repo; actual firmware lives in external 2K-GH/GDx and 2K-GH/Jx.) |
| [panopticon](https://github.com/Panopticon-AI-team/panopticon) | `panopticon_blade_env` | `plane_1_simulation` | `gym/blade/envs/blade.py`, `gym/blade/Game.py`, `gym/blade/mission`, `gym/blade/units`, `client` | BLADE OpenAI Gymnasium military sim (Game, Scenario, Doctrine, PatrolMission, StrikeMission) |
| [snowglobe](https://github.com/IQTLabs/snowglobe) | `snowglobe_wargame` | `plane_1_simulation` | `src/llm_snowglobe/core/control.py`, `src/llm_snowglobe/core/player.py`, `src/llm_snowglobe/tools/rag.py`, `examples` | IQT Labs LLM open-ended text wargame engine (Control, Player, Intelligent, RAG, terminal UI) |
| [WargamesAI](https://github.com/user1342/WargamesAI) | `wargames_ai_umpire` | `plane_1_simulation` | `WargamesAI/agents/agent.py`, `WargamesAI/coordination/game_runner.py`, `WargamesAI/coordination/umpire.py`, `WargamesAI/utils/easyRAG.py` | LLM wargaming toolkit (GameRunner, Umpire, StoryTeller, Agent, easyRAG, PDF persona tools) |
| [WarAgent](https://github.com/agiresearch/WarAgent) | `waragent_conflict_sim` | `plane_1_simulation` | `src/main.py`, `src/building_blocks`, `src/history_setting`, `src/prompt` | Historical multi-agent conflict simulation (WWI, WWII, Warring States profiles and board/stick) (Local Desktop clone working tree deleted; restore with git checkout -- .) |
| [generative_agents](https://github.com/joonspk-research/generative_agents) | `generative_agents_sim` | `plane_5_evolution_memory` | `environment/frontend_server/manage.py`, `environment/frontend_server/static_dirs`, `environment/frontend_server/storage` | Smallville town simulation frontend and memory/reflection/planning architecture (Local Desktop clone missing reverie/ backend; environment/ present.) |
| [ray](https://github.com/ray-project/ray) | `ray_cluster` | `plane_4_orchestration` | `python/ray`, `cpp`, `doc`, `docker` | Distributed Core, Data, Train, Tune, RLlib, and Serve compute runtime (Local Desktop clone partial; install ray wheel or re-clone cleanly.) |

### All-in-One repositories (23)

| Cloned repository | Tool name | AI plane | Source code modules used | Role in unified system |
|---|---|---|---|---|
| [ollama](https://github.com/ollama/ollama) | `ollama_server` | `plane_2_models` | `cmd`, `api`, `openai`, `server`, `llama`, `llm`, `runner`, `tools` | Local OpenAI-compatible GGUF model runner, API server, and CLI |
| [airllm](https://github.com/lyogavin/airllm) | `airllm_low_vram` | `plane_2_models` | `air_llm`, `examples`, `eval`, `training`, `rlhf` | Layer-wise and MoE per-expert streaming inference in 4-12 GB VRAM |
| [kimi-k3-in-c](https://github.com/FareedKhan-dev/kimi-k3-in-c.git) | `kimi_k3_cpu_engine` | `plane_2_models` | `src`, `include`, `benchmarks`, `examples`, `tools` | Portable C99 CPU-only inference engine for 2.78T Kimi K3 in ~8 GB RAM |
| [gpt4free](https://github.com/xtekky/gpt4free) | `g4f_proxy` | `plane_2_models` | `g4f`, `g4f-go`, `g4f_cli.py`, `models`, `etc` | Multi-provider unofficial LLM/media aggregator (g4f, g4f-go, g4f_cli.py) (Unofficial providers; disabled unless allow_unofficial_providers=True.) |
| [hermes-agent](https://github.com/NousResearch/hermes-agent) | `hermes_runtime` | `plane_4_orchestration` | `agent`, `hermes_cli`, `gateway`, `tools`, `skills`, `cron`, `providers`, `plugins` | Persistent CLI/gateway agent with subagents, cron, FTS5 recall, RPC tools, and skill learning |
| [OpenHands](https://github.com/OpenHands/OpenHands) | `openhands_canvas` | `plane_3_runtime_embodied` | `src`, `electron`, `docker`, `helm`, `specs`, `tools` | Self-hosted Agent Canvas control center and ACP container/remote backends |
| [agent-zero](https://github.com/agent0ai/agent-zero) | `agent_zero_os` | `plane_3_runtime_embodied` | `agent.py`, `initialize.py`, `agents`, `api`, `tools`, `skills`, `plugins`, `webui`, `docker` | Dockerized Linux desktop agent with browser DOM annotation, cowork, plugins, and skills |
| [aider](https://github.com/Aider-AI/aider) | `aider_coder` | `plane_3_runtime_embodied` | `aider`, `benchmark`, `scripts`, `tests` | Git-aware terminal AI pair programmer with repo-map and diff editing |
| [ouroboros](https://github.com/razzant/ouroboros) | `ouroboros_constitution` | `plane_4_orchestration` | `BIBLE.md`, `launcher.py`, `ouroboros`, `supervisor`, `prompts`, `skills`, `web` | Constitution-driven (BIBLE.md) persistent self-modifying agent with review gates and git continuity |
| [superpowers](https://github.com/obra/superpowers) | `superpowers_workflow` | `plane_4_orchestration` | `skills`, `hooks`, `scripts`, `AGENTS.md`, `GEMINI.md` | Composable engineering skills enforcing spec, plan, red/green TDD, and subagent review |
| [devika](https://github.com/stitionai/devika) | `devika_prototype` | `plane_3_runtime_embodied` | `devika.py`, `src`, `ui`, `benchmarks` | Experimental AI software engineer (devika.py, src/, ui/) kept as reference (Early incomplete prototype; kept for architectural reference.) |
| [SuperAGI](https://github.com/TransformerOptimus/SuperAGI) | `superagi_runner` | `plane_4_orchestration` | `main.py`, `cli2.py`, `superagi`, `gui`, `workspace`, `migrations` | Legacy Celery/Postgres/GUI autonomous agent runner (main.py, cli2.py, superagi/) (Legacy runner; superseded by hermes-agent and OpenHands.) |
| [EvoAgentX](https://github.com/EvoAgentX/EvoAgentX) | `evoagentx_workflow` | `plane_4_orchestration` | `evoagentx/workflow`, `evoagentx/agents`, `evoagentx/hitl`, `evoagentx/optimizers`, `evoagentx/tools`, `evoagentx/evaluators` | WorkFlowGenerator DAGs, HITLInterceptorAgent, built-in tools, and TextGrad/MIPRO/AFlow optimizers |
| [a-evolve](https://github.com/A-EVO-Lab/a-evolve) | `a_evolve_workspace` | `plane_5_evolution_memory` | `agent_evolve/api.py`, `agent_evolve/contract`, `agent_evolve/algorithms`, `agent_evolve/engine`, `agent_evolve/agents`, `seed_workspaces` | AgentWorkspace filesystem contract (prompts/skills/tools/memory), algorithms, and Git rollback |
| [ultron](https://github.com/modelscope/ultron) | `ultron_hub` | `plane_5_evolution_memory` | `ultron/server.py`, `ultron/services/memory`, `ultron/services/skill`, `ultron/services/harness`, `ultron/services/trajectory`, `ultron/api/sdk` | FastAPI Memory Hub, Skill Hub (clustering/crystallization), Harness Hub, and Trajectory Hub |
| [voyager](https://github.com/minedojo/voyager) | `voyager_skill_library` | `plane_5_evolution_memory` | `voyager`, `skill_library`, `installation` | Automatic curriculum, vector-indexed executable skill library, and iterative error feedback |
| [evolver](https://github.com/EvoMap/evolver) | `evolver_gep` | `plane_5_evolution_memory` | `index.js`, `cli-options.js`, `src`, `conformance`, `scripts` | Node.js GEP protocol engine encoding runtime history into Gene/Capsule assets with git stash rollback |
| [textgrad](https://github.com/zou-group/textgrad) | `textgrad_optimizer` | `plane_5_evolution_memory` | `textgrad`, `evaluation`, `examples`, `tests` | PyTorch-like autograd for textual feedback gradients optimizing prompts and chains |
| [openevolve](https://github.com/algorithmicsuperintelligence/openevolve) | `openevolve_code_search` | `plane_5_evolution_memory` | `openevolve-run.py`, `openevolve/controller.py`, `openevolve/database.py`, `openevolve/evaluator.py`, `configs` | Evolutionary coding agent (controller, database, evaluator, novelty_judge) for code/kernel discovery |
| [sia](https://github.com/hexo-ai/sia) | `sia_self_improver` | `plane_5_evolution_memory` | `sia`, `docs`, `tests` | Meta/Target/Feedback loop updating both task-agent harness code and model weights with web UI |
| [self_improving_coding_agent](https://github.com/MaximeRobeyns/self_improving_coding_agent) | `sica_self_editor` | `plane_5_evolution_memory` | `runner.py`, `base_agent`, `benchmark_data`, `sandbox`, `scripts` | Dockerized iterative coding agent (runner.py, base_agent, sandbox) evaluating and editing itself |
| [intercode](https://github.com/princeton-nlp/intercode) | `intercode_sandbox` | `plane_1_simulation` | `intercode`, `data`, `docker`, `experiments`, `run_demo.py` | Dockerized interactive Bash/SQL/Python code evaluation benchmark environment |
| [deep-neuroevolution](https://github.com/uber-research/deep-neuroevolution) | `deep_neuroevolution_trainer` | `plane_5_evolution_memory` | `es_distributed`, `gpu_implementation`, `configurations`, `visual_inspector`, `scripts` | Distributed Evolution Strategies and DeepGA for training neural RL policies |

## Low-RAM safeguards (16 GB hosts)

- Zero heavy frameworks (`torch`, `transformers`, `ray`, `rclpy`, `mavsdk`) load at startup; adapters resolve lazily.
- `config/system.low_ram.json` enforces `max_concurrent_models=1`, `max_concurrent_simulators=1`, `max_memory_cache_items=256`, and sequential offline evolution cycles.
- `RepoRegistry` resolves repos from `KRATOS_ROOT` / `ALL_IN_ONE_ROOT`, `external/Kratos` and `external/All-in-One`, or your existing Desktop clones without duplicating 7+ GB on disk.
- `HITLGate` enforces `PRE_EXECUTION` approval and numeric motion clamping before kinetic actuation or self-modification.

## Usage as an AI and as a Tool / MCP server

```bash
# Run unit tests (pure Python 3.10+ stdlib)
PYTHONPATH=src python -m unittest discover -s tests -v

# Inspect resolved repos and all 43 callable tools
PYTHONPATH=src python -m kratos_ai.cli status
PYTHONPATH=src python -m kratos_ai.cli tools

# Invoke any cloned repository as a safety-gated tool
PYTHONPATH=src python -m kratos_ai.cli invoke --tool hermes_runtime --action inspect
PYTHONPATH=src python -m kratos_ai.cli invoke --tool panopticon_blade_env --action inspect

# Run a 6-plane mission through recall -> tool dispatch -> coalition -> sim -> HITL -> trajectory
PYTHONPATH=src python -m kratos_ai.cli plan --mission "Recon northern drone sector" --provider dry_run

# Run one sequential offline evolution cycle
PYTHONPATH=src python -m kratos_ai.cli evolve --target skills

# Start the stdio MCP server (exposes all 43 repo tools + 3 AI orchestrator actions)
PYTHONPATH=src python -m kratos_ai.cli mcp
```
