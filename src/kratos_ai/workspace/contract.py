"""Filesystem workspace contract modeled on a-evolve and evolver."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from typing import Any


@dataclass(frozen=True, slots=True)
class SkillSpec:
    """Parsed skill metadata and body from skills/*/SKILL.md."""

    name: str
    description: str
    body: str
    path: Path


class AgentWorkspace:
    """Manages mutable prompts, skills, tools, and episodic memory on disk."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.prompts_dir = self.root / "prompts"
        self.skills_dir = self.root / "skills"
        self.tools_dir = self.root / "tools"
        self.memory_dir = self.root / "memory"
        self.evolution_dir = self.root / "evolution"

    def ensure_layout(self) -> None:
        for folder in (self.prompts_dir, self.skills_dir, self.tools_dir, self.memory_dir, self.evolution_dir):
            folder.mkdir(parents=True, exist_ok=True)

    def load_system_prompt(self) -> str:
        base_file = self.prompts_dir / "system.md"
        parts = [base_file.read_text(encoding="utf-8")] if base_file.is_file() else []
        fragments_dir = self.prompts_dir / "fragments"
        if fragments_dir.is_dir():
            for frag in sorted(fragments_dir.glob("*.md")):
                parts.append(frag.read_text(encoding="utf-8"))
        return "\n\n".join(p.strip() for p in parts if p.strip())

    def load_skills(self) -> list[SkillSpec]:
        skills: list[SkillSpec] = []
        if not self.skills_dir.is_dir():
            return skills
        for skill_md in sorted(self.skills_dir.glob("*/SKILL.md")):
            text = skill_md.read_text(encoding="utf-8")
            name, desc, body = self._parse_frontmatter(text, fallback_name=skill_md.parent.name)
            skills.append(SkillSpec(name=name, description=desc, body=body, path=skill_md))
        return skills

    def load_tool_registry(self) -> list[dict[str, Any]]:
        reg_file = self.tools_dir / "registry.json"
        if not reg_file.is_file():
            return []
        data = json.loads(reg_file.read_text(encoding="utf-8"))
        return list(data.get("tools", []))

    def append_episodic(self, entry: dict[str, Any], max_bytes: int = 2_000_000) -> Path:
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        path = self.memory_dir / "episodic.jsonl"
        if path.is_file() and path.stat().st_size > max_bytes:
            rotated = self.memory_dir / "episodic.prev.jsonl"
            path.replace(rotated)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return path

    def write_skill(self, name: str, description: str, body: str) -> Path:
        target = self.skills_dir / name / "SKILL.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        content = f"---\nname: {name}\ndescription: {description}\n---\n\n{body.strip()}\n"
        target.write_text(content, encoding="utf-8")
        return target

    def git_snapshot(self, message: str) -> bool:
        """Create a local git commit checkpoint when workspace lives inside a git repo."""
        try:
            subprocess.check_call(["git", "-C", str(self.root), "add", "."], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.check_call(["git", "-C", str(self.root), "commit", "-m", message], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    @staticmethod
    def _parse_frontmatter(text: str, fallback_name: str) -> tuple[str, str, str]:
        lines = text.splitlines()
        if len(lines) >= 3 and lines[0].strip() == "---":
            end_idx = None
            for i in range(1, len(lines)):
                if lines[i].strip() == "---":
                    end_idx = i
                    break
            if end_idx is not None:
                meta: dict[str, str] = {}
                for line in lines[1:end_idx]:
                    if ":" in line:
                        k, v = line.split(":", 1)
                        meta[k.strip()] = v.strip().strip('"').strip("'")
                body = "\n".join(lines[end_idx + 1 :]).strip()
                return meta.get("name", fallback_name), meta.get("description", ""), body
        return fallback_name, "", text.strip()
