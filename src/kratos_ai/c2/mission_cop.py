"""Real C2 COP, coalition planner, HSS threat avoidance, and asset inspection for all 20 Kratos repos."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
import subprocess
from typing import Any


def _git_ls_tree(root: Path, subpath: str, recursive: bool = False) -> list[str]:
    if not (root / ".git").exists():
        return []
    cmd = ["git", "-C", str(root), "ls-tree", "--name-only"]
    if recursive:
        cmd.append("-r")
    cmd.extend(["HEAD", subpath.rstrip("/") + "/"])
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _safe_ast_parse(source: str) -> ast.Module | None:
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def _list_dir_names(base: Path | None, rel: str = "") -> list[str]:
    if base is None:
        return []
    target = base / rel if rel else base
    if not target.is_dir():
        return []
    return sorted(p.name for p in target.iterdir())


class PanopticonCOPParser:
    """Parse Panopticon BLADE scenarios into a Common Operating Picture."""

    def list_scenarios(self, repo_path: Path | None) -> list[str]:
        if repo_path is None:
            return []
        scen_dir = repo_path / "gym" / "blade" / "scenarios"
        if not scen_dir.is_dir():
            return []
        return sorted(p.stem for p in scen_dir.glob("*.json"))

    def parse(self, repo_path: Path | None, scenario: str = "default_scenario") -> dict[str, Any]:
        if repo_path is None:
            return {"loaded": False, "reason": "panopticon repo not found locally"}
        scen_dir = repo_path / "gym" / "blade" / "scenarios"
        target = scen_dir / (scenario if scenario.endswith(".json") else f"{scenario}.json")
        if not target.is_file():
            return {
                "loaded": False,
                "reason": f"Scenario '{scenario}' not found in {scen_dir}",
                "available_scenarios": self.list_scenarios(repo_path),
            }
        raw = json.loads(target.read_text(encoding="utf-8"))
        sc = raw.get("currentScenario") or raw
        sides = [{"id": s.get("id"), "name": s.get("name"), "color": s.get("sideColor")} for s in sc.get("sides", [])]
        aircraft = []
        for ac in sc.get("aircraft", []):
            max_fuel = float(ac.get("maxFuel") or 1.0)
            cur_fuel = float(ac.get("currentFuel") or 0.0)
            aircraft.append(
                {
                    "id": ac.get("id"),
                    "name": ac.get("name"),
                    "side": ac.get("sideName"),
                    "class": ac.get("className"),
                    "lat": ac.get("latitude"),
                    "lon": ac.get("longitude"),
                    "alt_ft": ac.get("altitude"),
                    "speed_kts": ac.get("speed"),
                    "fuel_pct": round(100.0 * cur_fuel / max_fuel, 1) if max_fuel > 0 else 0.0,
                    "weapons_count": len(ac.get("weapons", [])),
                    "rtb": bool(ac.get("rtb", False)),
                }
            )
        airbases = [{"id": ab.get("id"), "name": ab.get("name"), "side": ab.get("sideName")} for ab in sc.get("airbases", [])]
        ships = [{"id": sh.get("id"), "name": sh.get("name"), "side": sh.get("sideName")} for sh in sc.get("ships", [])]
        actions_preview = []
        if aircraft and airbases:
            ab0, ac0 = airbases[0], aircraft[0]
            actions_preview.append(f"launch_aircraft_from_airbase('{ab0['id']}')")
            if ac0.get("lat") is not None and ac0.get("lon") is not None:
                actions_preview.append(f"move_aircraft('{ac0['id']}', [[{round(float(ac0['lat']) + 0.2, 4)}, {round(float(ac0['lon']) + 0.2, 4)}]])")
            actions_preview.append(f"aircraft_return_to_base('{ac0['id']}')")
        return {
            "loaded": True,
            "scenario_file": target.name,
            "scenario_id": sc.get("id"),
            "scenario_name": sc.get("name"),
            "sides": sides,
            "counts": {
                "sides": len(sides),
                "aircraft": len(aircraft),
                "airbases": len(airbases),
                "ships": len(ships),
                "facilities": len(sc.get("facilities", [])),
                "reference_points": len(sc.get("referencePoints", [])),
            },
            "aircraft": aircraft[:10],
            "airbases": airbases[:10],
            "ships": ships[:10],
            "blade_actions_sample": actions_preview,
            "available_scenarios": self.list_scenarios(repo_path),
        }


class SmartLLMCoalitionPlanner:
    """Safely AST-parse SMART-LLM/resources/robots.py and form heterogeneous robot teams."""

    def load_robots(self, repo_path: Path | None) -> list[dict[str, Any]]:
        if repo_path is None:
            return []
        robots_file = repo_path / "resources" / "robots.py"
        if not robots_file.is_file():
            return []
        tree = _safe_ast_parse(robots_file.read_text(encoding="utf-8"))
        if tree is None:
            return []
        named_dicts: dict[str, dict[str, Any]] = {}
        order: list[str] = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                vname = node.targets[0].id
                if isinstance(node.value, ast.Dict):
                    try:
                        val = ast.literal_eval(node.value)
                    except (ValueError, SyntaxError):
                        continue
                    if isinstance(val, dict) and "skills" in val:
                        named_dicts[vname] = val
                elif vname == "robots" and isinstance(node.value, ast.List):
                    for elt in node.value.elts:
                        if isinstance(elt, ast.Name):
                            order.append(elt.id)
        if order:
            return [named_dicts[k] for k in order if k in named_dicts]
        return list(named_dicts.values())

    def infer_required_skills(self, mission: str) -> list[str]:
        low = mission.lower()
        skills = ["GoToObject"]
        mapping = {
            "PickupObject": ("pick", "carry", "retrieve", "extract", "transport", "supply", "rescue"),
            "PutObject": ("place", "deliver", "drop", "put", "transport", "supply"),
            "OpenObject": ("open", "breach", "door", "hatch", "container", "enter"),
            "CloseObject": ("close", "seal", "shut"),
            "SwitchOn": ("activate", "turn on", "power", "scan", "sensor", "radar", "beacon", "recon", "survey"),
            "SwitchOff": ("disable", "shutdown", "deactivate", "turn off"),
            "BreakObject": ("break", "clear", "demolish"),
            "PushObject": ("push", "move", "clear"),
        }
        for skill, words in mapping.items():
            if any(w in low for w in words):
                skills.append(skill)
        if len(skills) == 1:
            skills.extend(["PickupObject", "SwitchOn"])
        return skills

    def allocate_coalition(self, mission: str, repo_path: Path | None, max_team_size: int = 4) -> dict[str, Any]:
        robots = self.load_robots(repo_path)
        required = self.infer_required_skills(mission)
        if not robots:
            return {"loaded_from_repo": False, "catalog_size": 0, "required_skills": required, "team": [], "uncovered_skills": required}
        uncovered = set(required)
        team: list[dict[str, Any]] = []
        used: set[str] = set()
        for _ in range(max_team_size):
            if not uncovered:
                break
            best_robot: dict[str, Any] | None = None
            best_cov: set[str] = set()
            for r in robots:
                rname = str(r.get("name", ""))
                if rname in used:
                    continue
                cov = set(r.get("skills", [])) & uncovered
                if len(cov) > len(best_cov):
                    best_robot = r
                    best_cov = cov
            if best_robot is None or not best_cov:
                break
            used.add(str(best_robot.get("name")))
            uncovered -= best_cov
            team.append(
                {
                    "name": best_robot.get("name"),
                    "covered_skills": sorted(best_cov),
                    "all_skills": list(best_robot.get("skills", [])),
                    "mass_capacity": best_robot.get("mass_capacity", best_robot.get("mass")),
                }
            )
        return {
            "loaded_from_repo": True,
            "catalog_size": len(robots),
            "required_skills": required,
            "team": team,
            "uncovered_skills": sorted(uncovered),
        }


class GridThreatPlanner:
    """Assess multi-agentic-drone HSS threat zones and platform battery RTB guards."""

    @staticmethod
    def assess(
        drones: list[dict[str, Any]] | None = None,
        threat_zones: list[dict[str, Any]] | None = None,
        low_battery_threshold: float = 25.0,
    ) -> dict[str, Any]:
        drones = drones or [
            {"id": "drone-1", "battery": 85.0, "x": 10.0, "y": 10.0, "target_x": 31.0, "target_y": 29.0},
            {"id": "drone-2", "battery": 20.0, "x": 12.0, "y": 14.0, "target_x": 45.0, "target_y": 40.0},
        ]
        zones = threat_zones or [{"id": "hss-1", "x": 30.0, "y": 28.0, "kill_zone_radius": 8.0}]
        platforms = []
        for d in drones:
            battery = float(d.get("battery", 100.0))
            dx = float(d.get("target_x", d.get("x", 0.0)))
            dy = float(d.get("target_y", d.get("y", 0.0)))
            x = float(d.get("x", 0.0))
            y = float(d.get("y", 0.0))
            overlaps = [
                str(z.get("id", "hss"))
                for z in zones
                if math.hypot(dx - float(z["x"]), dy - float(z["y"])) <= float(z["kill_zone_radius"])
            ]
            if battery < low_battery_threshold:
                strategy = "RETURN_TO_BASE"
            elif overlaps:
                strategy = "AVOID_THREATS"
            elif math.hypot(dx - x, dy - y) > 40.0 and battery < 45.0:
                strategy = "CAUTIOUS"
            else:
                strategy = "DIRECT"
            platforms.append(
                {
                    "id": d["id"],
                    "battery": battery,
                    "strategy": strategy,
                    "target_threat_overlaps": overlaps,
                }
            )
        return {"threat_zones": zones, "platforms": platforms}


class MavsdkSkillCatalog:
    """AST-extract real async/sync MAVSDK skills from embodied-drone-agents."""

    def extract(self, repo_path: Path | None) -> list[dict[str, Any]]:
        if repo_path is None:
            return []
        skills_dir = repo_path / "Agent-Drone" / "agent_d" / "skills"
        if not skills_dir.is_dir():
            return []
        skills: list[dict[str, Any]] = []
        for py_file in sorted(skills_dir.glob("*.py")):
            if py_file.name == "__init__.py":
                continue
            tree = _safe_ast_parse(py_file.read_text(encoding="utf-8"))
            if tree is None:
                continue
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    args = [a.arg for a in node.args.args if a.arg != "self"]
                    doc = ast.get_docstring(node) or ""
                    skills.append(
                        {
                            "skill": node.name,
                            "file": py_file.name,
                            "async": isinstance(node, ast.AsyncFunctionDef),
                            "args": args,
                            "summary": doc.splitlines()[0].strip() if doc else "",
                        }
                    )
        return skills


class KratosAssetInspector:
    """Inspect real source artifacts across all 20 Kratos repositories without heavy imports."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.cop_parser = PanopticonCOPParser()
        self.coalition_planner = SmartLLMCoalitionPlanner()
        self.mavsdk_catalog = MavsdkSkillCatalog()

    def inspect(self, repo_name: str, local_path: Path | None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = params or {}
        if repo_name == "panopticon":
            return {"inspector": "panopticon_blade", **self.cop_parser.parse(local_path, scenario=str(params.get("scenario", "default_scenario")))}
        if repo_name == "SMART-LLM":
            return {"inspector": "smart_llm_coalition", **self.coalition_planner.allocate_coalition(str(params.get("mission", "survey sector and deliver supplies")), local_path)}
        if repo_name == "embodied-drone-agents":
            skills = self.mavsdk_catalog.extract(local_path)
            return {"inspector": "mavsdk_skills", "skill_count": len(skills), "skills": skills}
        if repo_name == "multi-agentic-drone":
            assessment = GridThreatPlanner.assess(drones=params.get("drones"), threat_zones=params.get("threat_zones"))
            tile_types: list[str] = []
            if local_path and (local_path / "grid.py").is_file():
                text = (local_path / "grid.py").read_text(encoding="utf-8")
                tile_types = [m for m in ("EMPTY", "OBSTACLE", "BASE", "STATIONARY_ENEMY", "HSS") if m in text]
            return {"inspector": "grid_threat_planner", "tile_types": tile_types, **assessment}
        if repo_name == "PX4-Autopilot":
            return {"inspector": "px4_sitl", "sample_airframes": _list_dir_names(local_path, "ROMFS/px4fmu_common/init.d/airframes")[:15], "launch_files": _list_dir_names(local_path, "launch")[:15]}
        if repo_name == "ardupilot":
            vehicles = [d for d in ("ArduCopter", "ArduPlane", "Rover", "ArduSub") if local_path and (local_path / d).is_dir()]
            return {"inspector": "ardupilot_sitl", "vehicles": vehicles, "autotest_tools": _list_dir_names(local_path, "Tools/autotest")[:12]}
        if repo_name == "ardupilot_gazebo":
            return {"inspector": "ardupilot_gazebo", "worlds": _list_dir_names(local_path, "worlds"), "models_sample": _list_dir_names(local_path, "models")[:12]}
        if repo_name == "AirSim":
            return {"inspector": "airsim", "multirotor_clients": _list_dir_names(local_path, "PythonClient/multirotor")[:12], "ros2_pkgs": _list_dir_names(local_path, "ros2/src")[:10]}
        if repo_name == "navigation2":
            return {"inspector": "navigation2", "bringup_launches": _list_dir_names(local_path, "nav2_bringup/launch")}
        if repo_name == "ros2_control":
            return {"inspector": "ros2_control", "packages": [d for d in _list_dir_names(local_path) if not d.startswith(".")]}
        if repo_name == "linorobot2":
            return {"inspector": "linorobot2", "bringup_launches": _list_dir_names(local_path, "linorobot2_bringup/launch"), "urdf_items": _list_dir_names(local_path, "linorobot2_description/urdf")[:12]}
        if repo_name == "rbot":
            return {"inspector": "rbot", "maps": _list_dir_names(local_path, "maps"), "scripts": _list_dir_names(local_path, "scripts")}
        if repo_name == "LLM-Based-mobile-robot-path-planning":
            topics: list[str] = []
            if local_path:
                script = local_path / "turtlebot3_simulations" / "turtlebot3_gazebo" / "scripts" / "llm_path_planner.py"
                if script.is_file():
                    txt = script.read_text(encoding="utf-8")
                    topics = [t for t in ("/llm_waypoints", "/odom") if t in txt]
            return {"inspector": "llm_mobile_planner", "launches": _list_dir_names(local_path, "turtlebot3_simulations/turtlebot3_gazebo/launch"), "topics": topics}
        if repo_name == "DroneSwarmGPT":
            classes: list[str] = []
            if local_path and (local_path / "drone_swarm_gpt" / "main.py").is_file():
                tree = _safe_ast_parse((local_path / "drone_swarm_gpt" / "main.py").read_text(encoding="utf-8"))
                if tree:
                    classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
            return {"inspector": "droneswarm_gpt_ast", "lazy_torch": True, "classes": classes}
        if repo_name == "MSx":
            return {"inspector": "msx_docs", "pictures": _list_dir_names(local_path, "pictures")}
        if repo_name == "snowglobe":
            core_classes: list[str] = []
            if local_path and (local_path / "src" / "llm_snowglobe" / "core" / "control.py").is_file():
                tree = _safe_ast_parse((local_path / "src" / "llm_snowglobe" / "core" / "control.py").read_text(encoding="utf-8"))
                if tree:
                    core_classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
            return {"inspector": "snowglobe", "examples": _list_dir_names(local_path, "examples"), "control_classes": core_classes}
        if repo_name == "WargamesAI":
            umpire_methods: list[str] = []
            if local_path and (local_path / "WargamesAI" / "coordination" / "umpire.py").is_file():
                tree = _safe_ast_parse((local_path / "WargamesAI" / "coordination" / "umpire.py").read_text(encoding="utf-8"))
                if tree:
                    for n in tree.body:
                        if isinstance(n, ast.ClassDef) and n.name == "Umpire":
                            umpire_methods = [m.name for m in n.body if isinstance(m, ast.FunctionDef) and not m.name.startswith("_")]
            return {"inspector": "wargames_ai", "coordination_modules": _list_dir_names(local_path, "WargamesAI/coordination"), "umpire_methods": umpire_methods}
        if repo_name == "WarAgent":
            if local_path:
                return {"inspector": "waragent", "source": "workspace", "history_settings": _list_dir_names(local_path, "src/history_setting"), "building_blocks": _list_dir_names(local_path, "src/building_blocks")}
            git_files = _git_ls_tree(self.root, "kratos/WarAgent", recursive=True)
            return {
                "inspector": "waragent",
                "source": "git_head" if git_files else "missing",
                "tracked_files": len(git_files),
                "history_settings": sorted({p.split("/")[-1] for p in git_files if "/history_setting/" in p}),
                "building_blocks": sorted({p.split("/")[-1] for p in git_files if "/building_blocks/" in p}),
            }
        if repo_name == "generative_agents":
            return {"inspector": "generative_agents", "saved_simulations": _list_dir_names(local_path, "environment/frontend_server/storage")}
        if repo_name == "ray":
            return {"inspector": "ray_cluster", "python_modules_sample": _list_dir_names(local_path, "python/ray")[:15]}
        return {"inspector": repo_name, "entries": _list_dir_names(local_path)[:15]}
