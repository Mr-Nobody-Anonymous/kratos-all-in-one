"""Collective memory, FTS5 recall, executable skill crystallization, and GEP genes.

Combines patterns from ultron (Memory/Skill/Trajectory Hubs), hermes-agent (SQLite FTS5),
voyager (executable skill library), evolver (Gene/Capsule records), and generative_agents.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import sqlite3
import time


@dataclass(frozen=True, slots=True)
class MemoryRecord:
    """One structured memory item (pattern, error, preference, or tactical observation)."""

    kind: str
    content: str
    tags: tuple[str, ...] = ()
    importance: float = 0.5
    created_at: float = field(default_factory=time.time)


@dataclass(frozen=True, slots=True)
class StrategyGene:
    """Compact GEP-style strategy gene and capsule metadata (evolver pattern)."""

    gene_id: str
    trigger_pattern: str
    action_template: str
    success_count: int = 0
    failure_count: int = 0


class CollectiveMemoryHub:
    """Low-RAM SQLite + FTS5 backed memory, skill, and trajectory store."""

    def __init__(self, db_path: Path, cache_limit: int = 256) -> None:
        self.db_path = db_path
        self.cache_limit = cache_limit
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL,
                importance REAL NOT NULL,
                created_at REAL NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                kind, content, tags, content='memories', content_rowid='id'
            );
            CREATE TABLE IF NOT EXISTS skills (
                name TEXT PRIMARY KEY,
                description TEXT NOT NULL,
                code_or_steps TEXT NOT NULL,
                verified_runs INTEGER NOT NULL DEFAULT 0,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS genes (
                gene_id TEXT PRIMARY KEY,
                trigger_pattern TEXT NOT NULL,
                action_template TEXT NOT NULL,
                success_count INTEGER NOT NULL DEFAULT 0,
                failure_count INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS trajectories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mission TEXT NOT NULL,
                outcome TEXT NOT NULL,
                score REAL NOT NULL,
                payload_json TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def add_memory(self, record: MemoryRecord) -> int:
        tags_str = ",".join(record.tags)
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO memories (kind, content, tags, importance, created_at) VALUES (?, ?, ?, ?, ?)",
            (record.kind, record.content, tags_str, record.importance, record.created_at),
        )
        row_id = int(cur.lastrowid)
        cur.execute(
            "INSERT INTO memories_fts (rowid, kind, content, tags) VALUES (?, ?, ?, ?)",
            (row_id, record.kind, record.content, tags_str),
        )
        self._conn.commit()
        return row_id

    def recall(self, query: str, limit: int = 5) -> list[dict[str, object]]:
        tokens = [t for t in query.replace('"', " ").split() if t.isalnum()]
        if not tokens:
            return []
        fts_query = " OR ".join(tokens[:8])
        cur = self._conn.cursor()
        rows = cur.execute(
            """
            SELECT m.id, m.kind, m.content, m.tags, m.importance, m.created_at
            FROM memories_fts f
            JOIN memories m ON m.id = f.rowid
            WHERE memories_fts MATCH ?
            ORDER BY m.importance DESC, m.created_at DESC
            LIMIT ?
            """,
            (fts_query, min(limit, self.cache_limit)),
        ).fetchall()
        return [dict(r) for r in rows]

    def register_skill(self, name: str, description: str, code_or_steps: str, verified: bool = True) -> None:
        cur = self._conn.cursor()
        inc = 1 if verified else 0
        cur.execute(
            """
            INSERT INTO skills (name, description, code_or_steps, verified_runs, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                description = excluded.description,
                code_or_steps = excluded.code_or_steps,
                verified_runs = skills.verified_runs + ?,
                updated_at = excluded.updated_at
            """,
            (name, description, code_or_steps, inc, time.time(), inc),
        )
        self._conn.commit()

    def upsert_gene(self, gene: StrategyGene) -> None:
        self._conn.execute(
            """
            INSERT INTO genes (gene_id, trigger_pattern, action_template, success_count, failure_count)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(gene_id) DO UPDATE SET
                trigger_pattern = excluded.trigger_pattern,
                action_template = excluded.action_template,
                success_count = genes.success_count + excluded.success_count,
                failure_count = genes.failure_count + excluded.failure_count
            """,
            (gene.gene_id, gene.trigger_pattern, gene.action_template, gene.success_count, gene.failure_count),
        )
        self._conn.commit()

    def record_trajectory(self, mission: str, outcome: str, score: float, payload: dict[str, object]) -> int:
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO trajectories (mission, outcome, score, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (mission, outcome, score, json.dumps(payload), time.time()),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def crystallize_skill_from_memories(self, kind: str, min_hits: int = 2, skill_name: str | None = None) -> str | None:
        """Promote repeated validated memories into a reusable Skill Hub entry (ultron pattern)."""
        rows = self._conn.execute(
            "SELECT content FROM memories WHERE kind = ? ORDER BY importance DESC, created_at DESC LIMIT 10",
            (kind,),
        ).fetchall()
        if len(rows) < min_hits:
            return None
        target_name = skill_name or f"crystallized_{kind}"
        steps = "\n".join(f"- {r['content']}" for r in rows)
        self.register_skill(
            name=target_name,
            description=f"Crystallized from {len(rows)} '{kind}' collective memories.",
            code_or_steps=steps,
            verified=True,
        )
        return target_name
