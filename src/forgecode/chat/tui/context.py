# chat/tui/context.py

"""Détection du contexte pour les suggestions dynamiques (P2).

Collecte l'état de l'environnement (workspace, git, tests, mémoire)
pour alimenter la bannière TUI avec des suggestions contextuelles.

Cache TTL 30 s : évite de re-scanner à chaque bannière.

ADR-030 : async + gather (parallélisation).
ADR-031 : cache TTL 30 s.
ADR-032 : fallback None si git absent.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

#: TTL du cache (secondes).
_CACHE_TTL = 30.0


@dataclass(frozen=True)
class ContextSnapshot:
    """Photo de l'état de l'environnement."""

    workspace_files: int = 0
    workspace_languages: dict[str, int] = field(default_factory=dict)
    tests_failed: int = 0
    git_branch: str | None = None
    git_modified: int = 0
    memory_records: int = 0


class _ContextCache:
    """Cache TTL pour ``ContextSnapshot``."""

    def __init__(self, ttl: float = _CACHE_TTL) -> None:
        self._ttl = ttl
        self._value: tuple[float, ContextSnapshot] | None = None

    def get(self) -> ContextSnapshot | None:
        """Retourne le snapshot si en cache et non expiré."""
        if self._value is None:
            return None
        ts, snapshot = self._value
        if time.monotonic() - ts >= self._ttl:
            return None
        return snapshot

    def set(self, snapshot: ContextSnapshot) -> None:
        """Stocke le snapshot avec timestamp."""
        self._value = (time.monotonic(), snapshot)

    def clear(self) -> None:
        """Reset le cache (tests)."""
        self._value = None


_cache = _ContextCache()


def _clear_cache() -> None:
    """Reset le cache (tests)."""
    _cache.clear()


async def collect_context(workspace: Path) -> ContextSnapshot:
    """Collecte le contexte (async, avec cache TTL 30 s)."""
    cached = _cache.get()
    if cached is not None:
        return cached

    # Collecte parallèle
    files_task = asyncio.to_thread(_count_workspace_files, workspace)
    git_task = asyncio.to_thread(_git_info)
    tests_task = asyncio.to_thread(_count_failed_tests, workspace)
    memory_task = _count_memory_records()

    files, git, tests, memory = await asyncio.gather(
        files_task, git_task, tests_task, memory_task,
    )

    snapshot = ContextSnapshot(
        workspace_files=files[0],
        workspace_languages=files[1],
        tests_failed=tests,
        git_branch=git[0],
        git_modified=git[1],
        memory_records=memory,
    )
    _cache.set(snapshot)
    return snapshot


# ----------------------------------------------------------------------
# Sous-collecteurs (sync, appelés via to_thread)
# ----------------------------------------------------------------------


_LANG_MAP = {
    ".py": "python",
    ".md": "markdown",
    ".txt": "text",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".js": "javascript",
    ".ts": "typescript",
    ".rs": "rust",
    ".go": "go",
}


def _count_workspace_files(workspace: Path) -> tuple[int, dict[str, int]]:
    """Compte les fichiers + langages (max 5000 fichiers)."""
    if not workspace.exists():
        return 0, {}
    total = 0
    langs: dict[str, int] = {}
    for path in workspace.rglob("*"):
        if total >= 5000:
            break
        if not path.is_file() or path.name.startswith("."):
            continue
        total += 1
        ext = path.suffix.lower()
        lang = _LANG_MAP.get(ext)
        if lang is not None:
            langs[lang] = langs.get(lang, 0) + 1
    return total, langs


def _git_info() -> tuple[str | None, int]:
    """Retourne (branche, nb fichiers modifiés) ou (None, 0)."""
    try:
        branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            stderr=subprocess.DEVNULL, timeout=2,
        ).decode().strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain"],
            stderr=subprocess.DEVNULL, timeout=2,
        ).decode().strip()
        modified = len([l for l in status.splitlines() if l.strip()])
        return branch, modified
    except (
        FileNotFoundError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ):
        return None, 0


def _count_failed_tests(workspace: Path) -> int:
    """Compte les tests en échec depuis le cache pytest."""
    cache_path = workspace / ".pytest_cache" / "v" / "cache" / "lastfailed"
    if not cache_path.exists():
        return 0
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return len(data) if isinstance(data, dict) else 0
    except (OSError, ValueError):
        return 0


async def _count_memory_records() -> int:
    """Compte les records procéduraux (async)."""
    try:
        from forgecode.memory.procedural import (
            build_default_procedural_memory,
        )
        mem = build_default_procedural_memory()
        stats = await mem.stats()
        return int(stats.get("total", 0))
    except Exception:  # noqa: BLE001
        return 0
