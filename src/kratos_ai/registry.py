"""Local path resolver and health inspector for Kratos and All-in-One repositories."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
from typing import Iterable

from .catalog import REPO_CATALOG, RepoSpec, SourceGroup


@dataclass(frozen=True, slots=True)
class ResolvedRepo:
    """Resolved on-disk state for a cataloged repository."""

    spec: RepoSpec
    local_path: Path | None
    populated: bool
    source_mode: str


class RepoRegistry:
    """Resolves repositories without duplicating multi-GB clones on disk.

    Resolution order per group:
    1. Explicit environment variable (`KRATOS_ROOT` or `ALL_IN_ONE_ROOT`)
    2. Inline bundled directories (`kratos/<repo>` or `all-in-one/<repo>`)
    3. Submodule directories (`external/<Group>/<repo>`)
    4. Existing local Desktop clones (`~/Desktop/Kratos` and `~/Desktop/All in one`)
    """

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = (project_root or Path(__file__).resolve().parents[2]).resolve()
        home = Path.home()
        self.roots: dict[SourceGroup, list[tuple[str, Path]]] = {
            "Kratos": self._candidate_roots("KRATOS_ROOT", "kratos", "Kratos", home / "Desktop" / "Kratos"),
            "All-in-One": self._candidate_roots("ALL_IN_ONE_ROOT", "all-in-one", "All-in-One", home / "Desktop" / "All in one"),
        }

    def _candidate_roots(self, env_key: str, inline_name: str, external_name: str, desktop_fallback: Path) -> list[tuple[str, Path]]:
        candidates: list[tuple[str, Path]] = []
        env_val = os.environ.get(env_key)
        if env_val:
            candidates.append(("env", Path(env_val)))
        candidates.append(("inline", self.project_root / inline_name))
        candidates.append(("submodule", self.project_root / "external" / external_name))
        candidates.append(("desktop", desktop_fallback))
        return candidates

    @staticmethod
    def _is_populated(path: Path) -> bool:
        if not path.is_dir():
            return False
        for child in path.iterdir():
            if child.name != ".git":
                return True
        return False

    def resolve(self, repo_name: str) -> ResolvedRepo:
        spec_map = {s.name: s for s in REPO_CATALOG}
        if repo_name not in spec_map:
            raise KeyError(f"Unknown repository in catalog: {repo_name}")
        spec = spec_map[repo_name]
        for mode, base in self.roots[spec.group]:
            candidate = base / spec.name
            if self._is_populated(candidate):
                return ResolvedRepo(spec=spec, local_path=candidate, populated=True, source_mode=mode)
        return ResolvedRepo(spec=spec, local_path=None, populated=False, source_mode="uninitialized")

    def resolve_all(self, specs: Iterable[RepoSpec] = REPO_CATALOG) -> list[ResolvedRepo]:
        return [self.resolve(s.name) for s in specs]

    def system_summary(self) -> dict[str, object]:
        resolved = self.resolve_all()
        populated = [r for r in resolved if r.populated]
        disk = shutil.disk_usage(self.project_root)
        return {
            "total_cataloged": len(resolved),
            "kratos_count": sum(1 for r in resolved if r.spec.group == "Kratos"),
            "all_in_one_count": sum(1 for r in resolved if r.spec.group == "All-in-One"),
            "populated_locally": len(populated),
            "unpopulated": [r.spec.name for r in resolved if not r.populated],
            "free_disk_gb": round(disk.free / (1024 ** 3), 2),
        }
