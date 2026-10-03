# tests/agents/orchestrator/test_patch_store.py

from __future__ import annotations

import json
from pathlib import Path

from forgecode.agents.orchestrator.patch_store import (
    PATCH_FILE_NAME,
    PatchStore,
)


# ---------------------------------------------------------------------------
# INIT
# ---------------------------------------------------------------------------


def test_patch_file_path(tmp_path: Path):
    store = PatchStore(tmp_path)
    assert store.patch_file_path == tmp_path / PATCH_FILE_NAME


# ---------------------------------------------------------------------------
# SET / GET
# ---------------------------------------------------------------------------


def test_get_returns_none_when_empty(tmp_path: Path):
    store = PatchStore(tmp_path)
    assert store.get() is None


def test_set_then_get(tmp_path: Path):
    store = PatchStore(tmp_path)
    patch = {"path": "hello.py", "content": "print(1)"}

    store.set(patch)

    assert store.get() == patch


def test_set_persists_to_disk(tmp_path: Path):
    store = PatchStore(tmp_path)
    patch = {"path": "hello.py", "content": "x"}

    store.set(patch)

    patch_file = tmp_path / PATCH_FILE_NAME
    assert patch_file.exists()

    with open(patch_file, encoding="utf-8") as f:
        data = json.load(f)

    assert data == patch


def test_get_loads_from_disk(tmp_path: Path):
    """Si l'instance est nouvelle, elle doit lire le disque."""
    store1 = PatchStore(tmp_path)
    store1.set({"path": "hello.py"})

    store2 = PatchStore(tmp_path)
    assert store2.get() == {"path": "hello.py"}


def test_get_prefers_memory(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "forgecode.memory.py"})

    # Modifier le fichier sur disque
    (tmp_path / PATCH_FILE_NAME).write_text('{"path": "disk.py"}')

    # Doit retourner la version en mémoire
    assert store.get() == {"path": "forgecode.memory.py"}


def test_get_handles_corrupted_file(tmp_path: Path):
    store = PatchStore(tmp_path)
    (tmp_path / PATCH_FILE_NAME).write_text("not json")

    assert store.get() is None


# ---------------------------------------------------------------------------
# has_patch_for
# ---------------------------------------------------------------------------


def test_has_patch_for_no_patch(tmp_path: Path):
    store = PatchStore(tmp_path)
    assert store.has_patch_for("hello.py") is False


def test_has_patch_for_no_path_key(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"content": "x"})  # pas de "path"
    assert store.has_patch_for("hello.py") is False


def test_has_patch_for_exact_match(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "hello.py"})
    assert store.has_patch_for("hello.py") is True


def test_has_patch_for_name_match(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "src/hello.py"})
    assert store.has_patch_for("other/hello.py") is True


def test_has_patch_for_suffix_match(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "very/long/path/hello.py"})
    assert store.has_patch_for("path/hello.py") is True


def test_has_patch_for_no_match(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "hello.py"})
    assert store.has_patch_for("goodbye.py") is False


# ---------------------------------------------------------------------------
# CLEAR
# ---------------------------------------------------------------------------


def test_clear_removes_memory(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "hello.py"})
    store.clear()

    # Va lire le disque... qui est supprimé
    assert store.get() is None


def test_clear_removes_file(tmp_path: Path):
    store = PatchStore(tmp_path)
    store.set({"path": "hello.py"})

    patch_file = tmp_path / PATCH_FILE_NAME
    assert patch_file.exists()

    store.clear()
    assert not patch_file.exists()


def test_clear_idempotent(tmp_path: Path):
    store = PatchStore(tmp_path)
    # Ne doit pas planter si vide
    store.clear()
    store.clear()
    assert store.get() is None
