"""Verified catalog of all 43 repositories across Kratos (20) and All-in-One (23)."""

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
    """Metadata describing one upstream repository and its role in kratos_ai."""

    name: str
    group: SourceGroup
    plane: Plane
    role: str
    upstream_url: str
    adapter_target: str
    footprint: Literal["tiny", "light", "medium", "heavy"]
    os_target: Literal["cross-platform", "linux-wsl2", "docker"]
    caveat: str = ""


REPO_CATALOG: tuple[RepoSpec, ...] = (
    # --- Kratos (20 repositories) ---
    RepoSpec("PX4-Autopilot", "Kratos", "plane_0_control", "uORB/DDS flight autopilot and Gazebo SITL", "https://github.com/PX4/PX4-Autopilot", "kratos_ai.embodied.adapters.PX4MavsdkAdapter", "heavy", "linux-wsl2"),
    RepoSpec("ardupilot", "Kratos", "plane_0_control", "ArduCopter/Plane/Rover/Sub autopilot and SITL", "https://github.com/ArduPilot/ardupilot", "kratos_ai.embodied.adapters.ArduPilotAdapter", "heavy", "linux-wsl2"),
    RepoSpec("ardupilot_gazebo", "Kratos", "plane_1_simulation", "Gazebo Harmonic/Garden SITL bridge for ArduPilot", "https://github.com/ArduPilot/ardupilot_gazebo", "kratos_ai.embodied.adapters.ArduPilotAdapter", "medium", "linux-wsl2"),
    RepoSpec("AirSim", "Kratos", "plane_1_simulation", "Unreal/Unity 3D vehicle and drone simulator", "https://github.com/microsoft/AirSim", "kratos_ai.embodied.adapters.AirSimAdapter", "heavy", "cross-platform"),
    RepoSpec("ros2_control", "Kratos", "plane_0_control", "ROS 2 real-time hardware interface and controllers", "https://github.com/ros-controls/ros2_control", "kratos_ai.embodied.adapters.Ros2NavAdapter", "medium", "linux-wsl2"),
    RepoSpec("navigation2", "Kratos", "plane_0_control", "ROS 2 Nav2 planners, costmaps, BTs, collision monitor", "https://github.com/ros-navigation/navigation2", "kratos_ai.embodied.adapters.Ros2NavAdapter", "heavy", "linux-wsl2"),
    RepoSpec("linorobot2", "Kratos", "plane_0_control", "ROS 2 Jazzy 2WD/4WD/Mecanum + SLAM + Nav2 stack", "https://github.com/linorobot/linorobot2", "kratos_ai.embodied.adapters.Ros2NavAdapter", "medium", "linux-wsl2"),
    RepoSpec("rbot", "Kratos", "plane_1_simulation", "ROS 2 Jazzy + Gazebo Harmonic AMR reference workspace", "https://github.com/rlxai/rbot", "kratos_ai.embodied.adapters.Ros2NavAdapter", "medium", "linux-wsl2"),
    RepoSpec("embodied-drone-agents", "Kratos", "plane_3_runtime_embodied", "AutoGen + MAVSDK parameterized drone skill tools", "https://github.com/EmergenceAI/embodied-drone-agents", "kratos_ai.embodied.adapters.PX4MavsdkAdapter", "light", "linux-wsl2"),
    RepoSpec("LLM-Based-mobile-robot-path-planning", "Kratos", "plane_3_runtime_embodied", "Ollama dynamic waypoint generation pattern (ported to ROS 2)", "https://github.com/DC1one/LLM-Based-mobile-robot-path-planning", "kratos_ai.embodied.adapters.Ros2NavAdapter", "light", "linux-wsl2", caveat="Legacy ROS 1 code; adapt prompt/waypoint pipeline into ROS 2 Nav2."),
    RepoSpec("multi-agentic-drone", "Kratos", "plane_3_runtime_embodied", "CentralStrategist + DroneAgent fog-of-war/HSS threat planner", "https://github.com/yunyus/multi-agentic-drone", "kratos_ai.embodied.adapters.SwarmStrategistAdapter", "light", "cross-platform"),
    RepoSpec("SMART-LLM", "Kratos", "plane_3_runtime_embodied", "Task decomposition, coalition formation, and allocation", "https://github.com/SMARTlab-Purdue/SMART-LLM", "kratos_ai.embodied.adapters.SwarmStrategistAdapter", "light", "cross-platform"),
    RepoSpec("DroneSwarmGPT", "Kratos", "plane_3_runtime_embodied", "PyTorch MultiModalEncoder/DroneTransformer/DroneController head", "https://github.com/The-Swarm-Corporation/DroneSwarmGPT", "kratos_ai.embodied.adapters.SwarmStrategistAdapter", "medium", "cross-platform", caveat="Untrained PyTorch model skeleton; train in sim before live use."),
    RepoSpec("MSx", "Kratos", "plane_0_control", "2.4GHz ECM hardware architecture overview (GDx/Jx)", "https://github.com/2K-GH/MSx", "kratos_ai.embodied.adapters.MSxBridgeStub", "tiny", "cross-platform", caveat="Docs-only repo; actual firmware lives in 2K-GH/GDx and 2K-GH/Jx."),
    RepoSpec("panopticon", "Kratos", "plane_1_simulation", "BLADE OpenAI Gymnasium military simulation environment", "https://github.com/Panopticon-AI-team/panopticon", "kratos_ai.sim.environments.PanopticonBladeAdapter", "light", "cross-platform"),
    RepoSpec("snowglobe", "Kratos", "plane_1_simulation", "LLM open-ended text wargame engine (Control/Player/RAG)", "https://github.com/IQTLabs/snowglobe", "kratos_ai.sim.environments.WargameAdapter", "light", "cross-platform"),
    RepoSpec("WargamesAI", "Kratos", "plane_1_simulation", "LLM wargaming runner, umpire, PDF persona, dice/card engine", "https://github.com/user1342/WargamesAI", "kratos_ai.sim.environments.WargameAdapter", "light", "cross-platform"),
    RepoSpec("WarAgent", "Kratos", "plane_1_simulation", "Historical multi-agent conflict simulation", "https://github.com/agiresearch/WarAgent", "kratos_ai.sim.environments.WargameAdapter", "light", "cross-platform", caveat="Local Desktop clone working tree deleted; restore with git checkout -- ."),
    RepoSpec("generative_agents", "Kratos", "plane_5_evolution_memory", "Memory stream, reflection, planning, and town frontend", "https://github.com/joonspk-research/generative_agents", "kratos_ai.memory.hub.CollectiveMemoryHub", "medium", "cross-platform", caveat="Local Desktop clone missing reverie/ backend; environment/ present."),
    RepoSpec("ray", "Kratos", "plane_4_orchestration", "Distributed Tasks/Actors/RLlib/Serve cluster runtime", "https://github.com/ray-project/ray", "kratos_ai.sim.environments.RayClusterAdapter", "heavy", "cross-platform", caveat="Local Desktop clone partial; install ray wheel or re-clone cleanly."),
    # --- All-in-One (23 repositories) ---
    RepoSpec("ollama", "All-in-One", "plane_2_models", "Primary local OpenAI-compatible GGUF model runner", "https://github.com/ollama/ollama", "kratos_ai.models.router.ModelRouter", "medium", "cross-platform"),
    RepoSpec("airllm", "All-in-One", "plane_2_models", "Low-VRAM layer/expert streaming inference (70B-2.8T)", "https://github.com/lyogavin/airllm", "kratos_ai.models.router.ModelRouter", "medium", "cross-platform"),
    RepoSpec("kimi-k3-in-c", "All-in-One", "plane_2_models", "Portable C99 CPU-only inference for 2.78T Kimi K3", "https://github.com/FareedKhan-dev/kimi-k3-in-c.git", "kratos_ai.models.router.ModelRouter", "medium", "linux-wsl2"),
    RepoSpec("gpt4free", "All-in-One", "plane_2_models", "Multi-provider aggregator for disposable prototyping only", "https://github.com/xtekky/gpt4free", "kratos_ai.models.router.ModelRouter", "light", "cross-platform", caveat="Unofficial providers; disabled unless allow_unofficial_providers=True."),
    RepoSpec("hermes-agent", "All-in-One", "plane_4_orchestration", "Primary persistent agent loop, subagents, cron, FTS5, RPC", "https://github.com/NousResearch/hermes-agent", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "light", "cross-platform"),
    RepoSpec("OpenHands", "All-in-One", "plane_3_runtime_embodied", "Agent Canvas control center and ACP container backends", "https://github.com/OpenHands/OpenHands", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "medium", "docker"),
    RepoSpec("agent-zero", "All-in-One", "plane_3_runtime_embodied", "Dockerized Linux desktop, browser DOM, cowork, plugins", "https://github.com/agent0ai/agent-zero", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "medium", "docker"),
    RepoSpec("aider", "All-in-One", "plane_3_runtime_embodied", "Git-aware terminal code editing worker", "https://github.com/Aider-AI/aider", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "light", "cross-platform"),
    RepoSpec("ouroboros", "All-in-One", "plane_4_orchestration", "Constitutional BIBLE.md, identity continuity, review gates", "https://github.com/razzant/ouroboros", "kratos_ai.safety.hitl.HITLGate", "light", "cross-platform"),
    RepoSpec("superpowers", "All-in-One", "plane_4_orchestration", "Spec, plan, red/green TDD, and subagent review workflow", "https://github.com/obra/superpowers", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "tiny", "cross-platform"),
    RepoSpec("devika", "All-in-One", "plane_3_runtime_embodied", "Experimental coding agent reference (retired in favor of OpenHands/aider)", "https://github.com/stitionai/devika", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "light", "cross-platform", caveat="Early incomplete prototype; kept for architectural reference."),
    RepoSpec("SuperAGI", "All-in-One", "plane_4_orchestration", "Legacy Celery/Postgres agent runner reference", "https://github.com/TransformerOptimus/SuperAGI", "kratos_ai.runtime.orchestrator.KratosOrchestrator", "medium", "docker", caveat="Legacy runner; superseded by hermes-agent and OpenHands."),
    RepoSpec("EvoAgentX", "All-in-One", "plane_4_orchestration", "DAG workflow autoconstruction, HITLInterceptor, optimizers", "https://github.com/EvoAgentX/EvoAgentX", "kratos_ai.safety.hitl.HITLGate", "medium", "cross-platform"),
    RepoSpec("a-evolve", "All-in-One", "plane_5_evolution_memory", "AgentWorkspace filesystem contract and git rollback loop", "https://github.com/A-EVO-Lab/a-evolve", "kratos_ai.workspace.contract.AgentWorkspace", "light", "cross-platform"),
    RepoSpec("ultron", "All-in-One", "plane_5_evolution_memory", "Memory/Skill/Harness/Trajectory Hubs + Twinkle training", "https://github.com/modelscope/ultron", "kratos_ai.memory.hub.CollectiveMemoryHub", "medium", "cross-platform"),
    RepoSpec("voyager", "All-in-One", "plane_5_evolution_memory", "Curriculum + executable skill library + error feedback", "https://github.com/minedojo/voyager", "kratos_ai.memory.hub.CollectiveMemoryHub", "light", "cross-platform"),
    RepoSpec("evolver", "All-in-One", "plane_5_evolution_memory", "Node.js GEP Gene/Capsule mutations with git stash rollback", "https://github.com/EvoMap/evolver", "kratos_ai.evolution.engine.EvolutionEngine", "light", "cross-platform"),
    RepoSpec("textgrad", "All-in-One", "plane_5_evolution_memory", "Textual feedback backpropagation for prompts and chains", "https://github.com/zou-group/textgrad", "kratos_ai.evolution.engine.EvolutionEngine", "light", "cross-platform"),
    RepoSpec("openevolve", "All-in-One", "plane_5_evolution_memory", "Evolutionary code/algorithm/kernel search with evaluators", "https://github.com/algorithmicsuperintelligence/openevolve", "kratos_ai.evolution.engine.EvolutionEngine", "light", "cross-platform"),
    RepoSpec("sia", "All-in-One", "plane_5_evolution_memory", "Meta/Target/Feedback harness and weight self-improvement", "https://github.com/hexo-ai/sia", "kratos_ai.evolution.engine.EvolutionEngine", "medium", "docker"),
    RepoSpec("self_improving_coding_agent", "All-in-One", "plane_5_evolution_memory", "Benchmark -> archive -> self-edit Docker coding loop", "https://github.com/MaximeRobeyns/self_improving_coding_agent", "kratos_ai.evolution.engine.EvolutionEngine", "medium", "docker"),
    RepoSpec("intercode", "All-in-One", "plane_1_simulation", "Dockerized interactive Bash/SQL/Python code evaluation", "https://github.com/princeton-nlp/intercode", "kratos_ai.sim.environments.IntercodeSandboxAdapter", "medium", "docker"),
    RepoSpec("deep-neuroevolution", "All-in-One", "plane_5_evolution_memory", "Distributed ES and DeepGA policy weight evolution", "https://github.com/uber-research/deep-neuroevolution", "kratos_ai.evolution.engine.EvolutionEngine", "medium", "cross-platform"),
)


def catalog_by_name() -> dict[str, RepoSpec]:
    return {spec.name: spec for spec in REPO_CATALOG}


def catalog_by_plane() -> dict[str, list[RepoSpec]]:
    grouped: dict[str, list[RepoSpec]] = {}
    for spec in REPO_CATALOG:
        grouped.setdefault(spec.plane, []).append(spec)
    return grouped
