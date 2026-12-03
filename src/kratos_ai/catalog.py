"""Verified catalog of all 43 cloned repositories across Kratos (20) and All-in-One (23).

Every entry records its upstream source repository, internal code modules observed on disk,
runtime footprint, callable tool name, and architectural plane inside kratos_ai.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SourceGroup = Literal["Kratos", "All-in-One"]
Plane = Literal[
    "plane_0_control",
    "plane_1_simulation",
    "plane_2_models",
    "plane_3_runtime_embodied",
    "plane_4_orchestration",
    "plane_5_evolution_memory",
]


@dataclass(frozen=True, slots=True)
class RepoSpec:
    """Metadata describing one cloned upstream repository, its internals, and its tool/AI role."""

    name: str
    group: SourceGroup
    plane: Plane
    tool_name: str
    role: str
    upstream_url: str
    source_modules: tuple[str, ...]
    entrypoint_hint: str
    adapter_target: str
    footprint: Literal["tiny", "light", "medium", "heavy"]
    os_target: Literal["cross-platform", "linux-wsl2", "docker"]
    hitl_gated: bool = False
    caveat: str = ""


REPO_CATALOG: tuple[RepoSpec, ...] = (
    # --- Kratos (20 repositories) ---
    RepoSpec(
        "PX4-Autopilot", "Kratos", "plane_0_control", "px4_autopilot",
        "uORB/DDS autopilot stack, flight controllers, and Gazebo SITL",
        "https://github.com/PX4/PX4-Autopilot",
        ("src", "msg", "srv", "boards", "launch", "Tools"),
        "make px4_sitl gz_x500",
        "kratos_ai.embodied.adapters.PX4MavsdkAdapter",
        "heavy", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "ardupilot", "Kratos", "plane_0_control", "ardupilot_sitl",
        "ArduCopter, ArduPlane, Rover, ArduSub, AntennaTracker, and Blimp autopilot firmware/SITL",
        "https://github.com/ArduPilot/ardupilot",
        ("ArduCopter", "ArduPlane", "Rover", "ArduSub", "libraries", "Tools"),
        "Tools/autotest/sim_vehicle.py -v ArduCopter",
        "kratos_ai.embodied.adapters.ArduPilotAdapter",
        "heavy", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "ardupilot_gazebo", "Kratos", "plane_1_simulation", "ardupilot_gazebo_sim",
        "Gazebo Garden/Harmonic/Ionic/Jetty plugin, worlds, and vehicle models for ArduPilot SITL",
        "https://github.com/ArduPilot/ardupilot_gazebo",
        ("src", "include", "models", "worlds", "config"),
        "gz sim -v4 -r iris_runway.sdf",
        "kratos_ai.embodied.adapters.ArduPilotAdapter",
        "medium", "linux-wsl2",
    ),
    RepoSpec(
        "AirSim", "Kratos", "plane_1_simulation", "airsim_sim",
        "Unreal/Unity simulator with AirLib, MavLinkCom, PythonClient, and ROS/ROS2 bridges",
        "https://github.com/microsoft/AirSim",
        ("AirLib", "MavLinkCom", "PythonClient", "DroneServer", "ros", "ros2", "Unreal", "Unity"),
        "PythonClient/multirotor/hello_drone.py",
        "kratos_ai.embodied.adapters.AirSimAdapter",
        "heavy", "cross-platform", hitl_gated=True,
    ),
    RepoSpec(
        "ros2_control", "Kratos", "plane_0_control", "ros2_control_hw",
        "ROS 2 hardware_interface, controller_manager, joint_limits, and transmission_interface",
        "https://github.com/ros-controls/ros2_control",
        ("controller_manager", "hardware_interface", "controller_interface", "joint_limits", "ros2controlcli"),
        "ros2 control list_controllers",
        "kratos_ai.embodied.adapters.Ros2NavAdapter",
        "medium", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "navigation2", "Kratos", "plane_0_control", "nav2_stack",
        "ROS 2 Nav2 planners, MPPI/DWB/RPP controllers, costmap_2d, BT navigator, and collision_monitor",
        "https://github.com/ros-navigation/navigation2",
        ("nav2_bt_navigator", "nav2_planner", "nav2_mppi_controller", "nav2_costmap_2d", "nav2_collision_monitor", "nav2_simple_commander"),
        "ros2 launch nav2_bringup navigation_launch.py",
        "kratos_ai.embodied.adapters.Ros2NavAdapter",
        "heavy", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "linorobot2", "Kratos", "plane_0_control", "linorobot2_amr",
        "ROS 2 Jazzy 2WD/4WD/Mecanum robot description, bringup, Gazebo, and Nav2 SLAM stack",
        "https://github.com/linorobot/linorobot2",
        ("linorobot2_base", "linorobot2_bringup", "linorobot2_description", "linorobot2_gazebo", "linorobot2_navigation"),
        "ros2 launch linorobot2_gazebo gazebo.launch.py",
        "kratos_ai.embodied.adapters.Ros2NavAdapter",
        "medium", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "rbot", "Kratos", "plane_1_simulation", "rbot_amr_sim",
        "ROS 2 Jazzy and Gazebo Harmonic AMR simulation stack with maps and ros2_control",
        "https://github.com/rlxai/rbot",
        ("src", "maps", "scripts", "docker", "tests"),
        "ros2 launch rbot simulation.launch.py",
        "kratos_ai.embodied.adapters.Ros2NavAdapter",
        "medium", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "embodied-drone-agents", "Kratos", "plane_3_runtime_embodied", "mavsdk_drone_agent",
        "AutoGen DroneControlAgent with MAVSDK skills (takeoff, fly_to, circle, follow_me, RTL)",
        "https://github.com/EmergenceAI/embodied-drone-agents",
        ("Agent-Drone/main.py", "Agent-Drone/agent_d/drone_control_agent.py", "Agent-Drone/agent_d/skills", "InitialAgent-D"),
        "python Agent-Drone/main.py",
        "kratos_ai.embodied.adapters.PX4MavsdkAdapter",
        "light", "linux-wsl2", hitl_gated=True,
    ),
    RepoSpec(
        "LLM-Based-mobile-robot-path-planning", "Kratos", "plane_3_runtime_embodied", "llm_mobile_waypoint_planner",
        "Ollama + voice-command waypoint planner (llm_path_planner.py, waypoint_executor.py) for TurtleBot3",
        "https://github.com/DC1one/LLM-Based-mobile-robot-path-planning",
        ("turtlebot3_description", "turtlebot3_simulations/turtlebot3_gazebo/scripts", "turtlebot3_simulations/turtlebot3_gazebo/launch"),
        "roslaunch turtlebot3_gazebo corridor_01.launch",
        "kratos_ai.embodied.adapters.Ros2NavAdapter",
        "light", "linux-wsl2", hitl_gated=True,
        caveat="Legacy ROS 1 code; adapt llm_path_planner.py prompt/waypoint logic into ROS 2 Nav2.",
    ),
    RepoSpec(
        "multi-agentic-drone", "Kratos", "plane_3_runtime_embodied", "swarm_strategist_sim",
        "CentralStrategist + DroneAgent 2D grid sim with fog-of-war, battery, missiles, and HSS threats",
        "https://github.com/yunyus/multi-agentic-drone",
        ("main.py", "central_strategist.py", "drone_agent.py", "simulation_engine.py", "grid.py", "missile_system.py"),
        "python main.py",
        "kratos_ai.embodied.adapters.SwarmStrategistAdapter",
        "light", "cross-platform",
    ),
    RepoSpec(
        "SMART-LLM", "Kratos", "plane_3_runtime_embodied", "smart_llm_coalition",
        "Multi-robot LLM task decomposition, coalition formation, and task allocation in AI2-THOR",
        "https://github.com/SMARTlab-Purdue/SMART-LLM",
        ("scripts/run_llm.py", "scripts/execute_plan.py", "resources/robots.py", "data"),
        "python scripts/run_llm.py --floor-plan 1",
        "kratos_ai.embodied.adapters.SwarmStrategistAdapter",
        "light", "cross-platform",
    ),
    RepoSpec(
        "DroneSwarmGPT", "Kratos", "plane_3_runtime_embodied", "droneswarm_neural_head",
        "PyTorch MultiModalEncoder, DroneTransformer, and DroneController formation/clamp module",
        "https://github.com/The-Swarm-Corporation/DroneSwarmGPT",
        ("drone_swarm_gpt/main.py", "drone_swarm_gpt/multi_stream_encoder.py", "example.py"),
        "python example.py",
        "kratos_ai.embodied.adapters.SwarmStrategistAdapter",
        "medium", "cross-platform",
        caveat="Untrained PyTorch model skeleton; train in sim before live use.",
    ),
    RepoSpec(
        "MSx", "Kratos", "plane_0_control", "msx_hardware_bridge",
        "2.4GHz ECM hardware architecture overview referencing external ESP32-CAM/Arduino/nRF24L01+ repos",
        "https://github.com/2K-GH/MSx",
        ("README.md", "pictures"),
        "docs-only (clone https://github.com/2K-GH/GDx and https://github.com/2K-GH/Jx)",
        "kratos_ai.embodied.adapters.MSxBridgeStub",
        "tiny", "cross-platform", hitl_gated=True,
        caveat="Docs-only repo; actual firmware lives in external 2K-GH/GDx and 2K-GH/Jx.",
    ),
    RepoSpec(
        "panopticon", "Kratos", "plane_1_simulation", "panopticon_blade_env",
        "BLADE OpenAI Gymnasium military sim (Game, Scenario, Doctrine, PatrolMission, StrikeMission)",
        "https://github.com/Panopticon-AI-team/panopticon",
        ("gym/blade/envs/blade.py", "gym/blade/Game.py", "gym/blade/mission", "gym/blade/units", "client"),
        "python gym/scripts/simple_demo/demo.py",
        "kratos_ai.sim.environments.PanopticonBladeAdapter",
        "light", "cross-platform",
    ),
    RepoSpec(
        "snowglobe", "Kratos", "plane_1_simulation", "snowglobe_wargame",
        "IQT Labs LLM open-ended text wargame engine (Control, Player, Intelligent, RAG, terminal UI)",
        "https://github.com/IQTLabs/snowglobe",
        ("src/llm_snowglobe/core/control.py", "src/llm_snowglobe/core/player.py", "src/llm_snowglobe/tools/rag.py", "examples"),
        "python examples/haiwire.py",
        "kratos_ai.sim.environments.WargameAdapter",
        "light", "cross-platform",
    ),
    RepoSpec(
        "WargamesAI", "Kratos", "plane_1_simulation", "wargames_ai_umpire",
        "LLM wargaming toolkit (GameRunner, Umpire, StoryTeller, Agent, easyRAG, PDF persona tools)",
        "https://github.com/user1342/WargamesAI",
        ("WargamesAI/agents/agent.py", "WargamesAI/coordination/game_runner.py", "WargamesAI/coordination/umpire.py", "WargamesAI/utils/easyRAG.py"),
        "python -m WargamesAI",
        "kratos_ai.sim.environments.WargameAdapter",
        "light", "cross-platform",
    ),
    RepoSpec(
        "WarAgent", "Kratos", "plane_1_simulation", "waragent_conflict_sim",
        "Historical multi-agent conflict simulation (WWI, WWII, Warring States profiles and board/stick)",
        "https://github.com/agiresearch/WarAgent",
        ("src/main.py", "src/building_blocks", "src/history_setting", "src/prompt"),
        "git checkout -- . && python src/main.py",
        "kratos_ai.sim.environments.WargameAdapter",
        "light", "cross-platform",
        caveat="Local Desktop clone working tree deleted; restore with git checkout -- .",
    ),
    RepoSpec(
        "generative_agents", "Kratos", "plane_5_evolution_memory", "generative_agents_sim",
        "Smallville town simulation frontend and memory/reflection/planning architecture",
        "https://github.com/joonspk-research/generative_agents",
        ("environment/frontend_server/manage.py", "environment/frontend_server/static_dirs", "environment/frontend_server/storage"),
        "python environment/frontend_server/manage.py runserver",
        "kratos_ai.memory.hub.CollectiveMemoryHub",
        "medium", "cross-platform",
        caveat="Local Desktop clone missing reverie/ backend; environment/ present.",
    ),
    RepoSpec(
        "ray", "Kratos", "plane_4_orchestration", "ray_cluster",
        "Distributed Core, Data, Train, Tune, RLlib, and Serve compute runtime",
        "https://github.com/ray-project/ray",
        ("python/ray", "cpp", "doc", "docker"),
        "ray start --head",
        "kratos_ai.sim.environments.RayClusterAdapter",
        "heavy", "cross-platform",
        caveat="Local Desktop clone partial; install ray wheel or re-clone cleanly.",
    ),
    # --- All-in-One (23 repositories) ---
    RepoSpec(
        "ollama", "All-in-One", "plane_2_models", "ollama_server",
        "Local OpenAI-compatible GGUF model runner, API server, and CLI",
        "https://github.com/ollama/ollama",
        ("cmd", "api", "openai", "server", "llama", "llm", "runner", "tools"),
        "ollama serve",
        "kratos_ai.models.router.ModelRouter",
        "medium", "cross-platform",
    ),
    RepoSpec(
        "airllm", "All-in-One", "plane_2_models", "airllm_low_vram",
        "Layer-wise and MoE per-expert streaming inference in 4-12 GB VRAM",
        "https://github.com/lyogavin/airllm",
        ("air_llm", "examples", "eval", "training", "rlhf"),
        "python examples/run_airllm.py",
        "kratos_ai.models.router.ModelRouter",
        "medium", "cross-platform",
    ),
    RepoSpec(
        "kimi-k3-in-c", "All-in-One", "plane_2_models", "kimi_k3_cpu_engine",
        "Portable C99 CPU-only inference engine for 2.78T Kimi K3 in ~8 GB RAM",
        "https://github.com/FareedKhan-dev/kimi-k3-in-c.git",
        ("src", "include", "benchmarks", "examples", "tools"),
        "make && ./bin/k3",
        "kratos_ai.models.router.ModelRouter",
        "medium", "linux-wsl2",
    ),
    RepoSpec(
        "gpt4free", "All-in-One", "plane_2_models", "g4f_proxy",
        "Multi-provider unofficial LLM/media aggregator (g4f, g4f-go, g4f_cli.py)",
        "https://github.com/xtekky/gpt4free",
        ("g4f", "g4f-go", "g4f_cli.py", "models", "etc"),
        "python g4f_cli.py",
        "kratos_ai.models.router.ModelRouter",
        "light", "cross-platform",
        caveat="Unofficial providers; disabled unless allow_unofficial_providers=True.",
    ),
    RepoSpec(
        "hermes-agent", "All-in-One", "plane_4_orchestration", "hermes_runtime",
        "Persistent CLI/gateway agent with subagents, cron, FTS5 recall, RPC tools, and skill learning",
        "https://github.com/NousResearch/hermes-agent",
        ("agent", "hermes_cli", "gateway", "tools", "skills", "cron", "providers", "plugins"),
        "python -m hermes_cli",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "light", "cross-platform",
    ),
    RepoSpec(
        "OpenHands", "All-in-One", "plane_3_runtime_embodied", "openhands_canvas",
        "Self-hosted Agent Canvas control center and ACP container/remote backends",
        "https://github.com/OpenHands/OpenHands",
        ("src", "electron", "docker", "helm", "specs", "tools"),
        "npm run start",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "medium", "docker",
    ),
    RepoSpec(
        "agent-zero", "All-in-One", "plane_3_runtime_embodied", "agent_zero_os",
        "Dockerized Linux desktop agent with browser DOM annotation, cowork, plugins, and skills",
        "https://github.com/agent0ai/agent-zero",
        ("agent.py", "initialize.py", "agents", "api", "tools", "skills", "plugins", "webui", "docker"),
        "python agent.py",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "medium", "docker",
    ),
    RepoSpec(
        "aider", "All-in-One", "plane_3_runtime_embodied", "aider_coder",
        "Git-aware terminal AI pair programmer with repo-map and diff editing",
        "https://github.com/Aider-AI/aider",
        ("aider", "benchmark", "scripts", "tests"),
        "python -m aider",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "light", "cross-platform", hitl_gated=True,
    ),
    RepoSpec(
        "ouroboros", "All-in-One", "plane_4_orchestration", "ouroboros_constitution",
        "Constitution-driven (BIBLE.md) persistent self-modifying agent with review gates and git continuity",
        "https://github.com/razzant/ouroboros",
        ("BIBLE.md", "launcher.py", "ouroboros", "supervisor", "prompts", "skills", "web"),
        "python launcher.py",
        "kratos_ai.safety.hitl.HITLGate",
        "light", "cross-platform", hitl_gated=True,
    ),
    RepoSpec(
        "superpowers", "All-in-One", "plane_4_orchestration", "superpowers_workflow",
        "Composable engineering skills enforcing spec, plan, red/green TDD, and subagent review",
        "https://github.com/obra/superpowers",
        ("skills", "hooks", "scripts", "AGENTS.md", "GEMINI.md"),
        "read skills/ for workflow discipline",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "tiny", "cross-platform",
    ),
    RepoSpec(
        "devika", "All-in-One", "plane_3_runtime_embodied", "devika_prototype",
        "Experimental AI software engineer (devika.py, src/, ui/) kept as reference",
        "https://github.com/stitionai/devika",
        ("devika.py", "src", "ui", "benchmarks"),
        "python devika.py",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "light", "cross-platform",
        caveat="Early incomplete prototype; kept for architectural reference.",
    ),
    RepoSpec(
        "SuperAGI", "All-in-One", "plane_4_orchestration", "superagi_runner",
        "Legacy Celery/Postgres/GUI autonomous agent runner (main.py, cli2.py, superagi/)",
        "https://github.com/TransformerOptimus/SuperAGI",
        ("main.py", "cli2.py", "superagi", "gui", "workspace", "migrations"),
        "python cli2.py",
        "kratos_ai.runtime.orchestrator.KratosOrchestrator",
        "medium", "docker",
        caveat="Legacy runner; superseded by hermes-agent and OpenHands.",
    ),
    RepoSpec(
        "EvoAgentX", "All-in-One", "plane_4_orchestration", "evoagentx_workflow",
        "WorkFlowGenerator DAGs, HITLInterceptorAgent, built-in tools, and TextGrad/MIPRO/AFlow optimizers",
        "https://github.com/EvoAgentX/EvoAgentX",
        ("evoagentx/workflow", "evoagentx/agents", "evoagentx/hitl", "evoagentx/optimizers", "evoagentx/tools", "evoagentx/evaluators"),
        "python examples/workflow_demo.py",
        "kratos_ai.safety.hitl.HITLGate",
        "medium", "cross-platform",
    ),
    RepoSpec(
        "a-evolve", "All-in-One", "plane_5_evolution_memory", "a_evolve_workspace",
        "AgentWorkspace filesystem contract (prompts/skills/tools/memory), algorithms, and Git rollback",
        "https://github.com/A-EVO-Lab/a-evolve",
        ("agent_evolve/api.py", "agent_evolve/contract", "agent_evolve/algorithms", "agent_evolve/engine", "agent_evolve/agents", "seed_workspaces"),
        "python -c 'import agent_evolve as ae'",
        "kratos_ai.workspace.contract.AgentWorkspace",
        "light", "cross-platform", hitl_gated=True,
    ),
    RepoSpec(
        "ultron", "All-in-One", "plane_5_evolution_memory", "ultron_hub",
        "FastAPI Memory Hub, Skill Hub (clustering/crystallization), Harness Hub, and Trajectory Hub",
        "https://github.com/modelscope/ultron",
        ("ultron/server.py", "ultron/services/memory", "ultron/services/skill", "ultron/services/harness", "ultron/services/trajectory", "ultron/api/sdk"),
        "python -m ultron.cli",
        "kratos_ai.memory.hub.CollectiveMemoryHub",
        "medium", "cross-platform",
    ),
    RepoSpec(
        "voyager", "All-in-One", "plane_5_evolution_memory", "voyager_skill_library",
        "Automatic curriculum, vector-indexed executable skill library, and iterative error feedback",
        "https://github.com/minedojo/voyager",
        ("voyager", "skill_library", "installation"),
        "python -c 'from voyager import Voyager'",
        "kratos_ai.memory.hub.CollectiveMemoryHub",
        "light", "cross-platform",
    ),
    RepoSpec(
        "evolver", "All-in-One", "plane_5_evolution_memory", "evolver_gep",
        "Node.js GEP protocol engine encoding runtime history into Gene/Capsule assets with git stash rollback",
        "https://github.com/EvoMap/evolver",
        ("index.js", "cli-options.js", "src", "conformance", "scripts"),
        "node index.js",
        "kratos_ai.evolution.engine.EvolutionEngine",
        "light", "cross-platform", hitl_gated=True,
    ),
    RepoSpec(
        "textgrad", "All-in-One", "plane_5_evolution_memory", "textgrad_optimizer",
        "PyTorch-like autograd for textual feedback gradients optimizing prompts and chains",
        "https://github.com/zou-group/textgrad",
        ("textgrad", "evaluation", "examples", "tests"),
        "python -c 'import textgrad as tg'",
        "kratos_ai.evolution.engine.EvolutionEngine",
        "light", "cross-platform",
    ),
    RepoSpec(
        "openevolve", "All-in-One", "plane_5_evolution_memory", "openevolve_code_search",
        "Evolutionary coding agent (controller, database, evaluator, novelty_judge) for code/kernel discovery",
        "https://github.com/algorithmicsuperintelligence/openevolve",
        ("openevolve-run.py", "openevolve/controller.py", "openevolve/database.py", "openevolve/evaluator.py", "configs"),
        "python openevolve-run.py <program> <evaluator>",
        "kratos_ai.evolution.engine.EvolutionEngine",
        "light", "cross-platform", hitl_gated=True,
    ),
    RepoSpec(
        "sia", "All-in-One", "plane_5_evolution_memory", "sia_self_improver",
        "Meta/Target/Feedback loop updating both task-agent harness code and model weights with web UI",
        "https://github.com/hexo-ai/sia",
        ("sia", "docs", "tests"),
        "sia run --task gpqa --max_gen 5 --sandbox docker",
        "kratos_ai.evolution.engine.EvolutionEngine",
        "medium", "docker", hitl_gated=True,
    ),
    RepoSpec(
        "self_improving_coding_agent", "All-in-One", "plane_5_evolution_memory", "sica_self_editor",
        "Dockerized iterative coding agent (runner.py, base_agent, sandbox) evaluating and editing itself",
        "https://github.com/MaximeRobeyns/self_improving_coding_agent",
        ("runner.py", "base_agent", "benchmark_data", "sandbox", "scripts"),
        "python runner.py --iterations 5",
        "kratos_ai.evolution.engine.EvolutionEngine",
        "medium", "docker", hitl_gated=True,
    ),
    RepoSpec(
        "intercode", "All-in-One", "plane_1_simulation", "intercode_sandbox",
        "Dockerized interactive Bash/SQL/Python code evaluation benchmark environment",
        "https://github.com/princeton-nlp/intercode",
        ("intercode", "data", "docker", "experiments", "run_demo.py"),
        "python run_demo.py",
        "kratos_ai.sim.environments.IntercodeSandboxAdapter",
        "medium", "docker",
    ),
    RepoSpec(
        "deep-neuroevolution", "All-in-One", "plane_5_evolution_memory", "deep_neuroevolution_trainer",
        "Distributed Evolution Strategies and DeepGA for training neural RL policies",
        "https://github.com/uber-research/deep-neuroevolution",
        ("es_distributed", "gpu_implementation", "configurations", "visual_inspector", "scripts"),
        "python -m es_distributed.main",
        "kratos_ai.evolution.engine.EvolutionEngine",
        "medium", "cross-platform", hitl_gated=True,
    ),
)


def catalog_by_name() -> dict[str, RepoSpec]:
    return {spec.name: spec for spec in REPO_CATALOG}


def catalog_by_tool() -> dict[str, RepoSpec]:
    return {spec.tool_name: spec for spec in REPO_CATALOG}


def catalog_by_plane() -> dict[str, list[RepoSpec]]:
    grouped: dict[str, list[RepoSpec]] = {}
    for spec in REPO_CATALOG:
        grouped.setdefault(spec.plane, []).append(spec)
    return grouped
