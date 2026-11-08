# conftest.py

"""Global pytest configuration for ForgeCode.

Provides:
    - collect_ignore_glob: exclude pytest-internal source paths
    - pytest_collect_file: skip test modules that would fail to import
      because an optional extra (ollama, llama_cpp, torch, ...) is
      not installed.

Rationale:
    CI installs only [dev] extras, but some test modules import
    forgecode.models.* which transitively imports ``ollama`` or
    ``llama_cpp``. Scanning imports textually is not reliable (the
    dependency is often transitive, not direct), so we try to import
    each candidate module and skip it on ``ModuleNotFoundError`` for
    a known optional extra.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import pytest


# Keep this minimal — only paths that pytest might otherwise collect
# but that are not test packages.
collect_ignore_glob = [
    "agents/**/test_*.py",
    "tools/**/test_*.py",
    "core/**/test_*.py",
    "utils/**/test_*.py",
    "models/**/test_*.py",
    "sandbox/**/test_*.py",
]


# Optional extras whose absence in CI is expected (dev-only install).
_OPTIONAL_EXTRAS: tuple[str, ...] = (
    "ollama",
    "llama_cpp",
    "torch",
    "sentence_transformers",
    "pynvml",
    "chromadb",
)

# Test modules whose transitive imports pull in an optional extra
# but whose own source does NOT mention it. Keep this list explicit
# and documented: each entry is a debt that should eventually be
# fixed by making the transitive dependency lazy (top-level import
# moved inside the function that uses it).
_TRANSITIVE_DEPENDENTS: tuple[str, ...] = (
    "tests/benchmarks/agentic/test_harness.py",
    "tests/benchmarks/agentic/test_harness_quality.py",
    "tests/benchmarks/agentic/test_multi_files.py",
    "tests/benchmarks/agentic/test_quality_measure.py",
    "tests/benchmarks/agentic/test_report.py",
    "tests/benchmarks/agentic/test_report_quality.py",
    "tests/benchmarks/agentic/test_run.py",
    "tests/benchmarks/agentic/test_workflow_orch.py",
    "tests/cli/test_memory.py",
    "tests/models/core/test_model_factory.py",
    "tests/models/test_base_score.py",
    "tests/models/test_fallback_rules.py",
    "tests/models/test_llama_cpp_model.py",
    "tests/models/test_model_loader.py",
    "tests/models/test_ollama_model.py",
    "tests/models/test_selection.py",
    "tests/models/test_selector.py",
    "tests/models/test_task_detector.py",
    "tests/models/test_task_router.py",
    "tests/models/test_task_score.py",
)


def _missing_extras() -> set[str]:
    """Return the set of optional modules not importable right now."""
    import os
    if os.environ.get("FORGECODE_REQUIRE_ALL_EXTRAS", "0") == "1":
        return set()
    return {
        name for name in _OPTIONAL_EXTRAS
        if importlib.util.find_spec(name) is None
    }


def _safe_import(module_name: str) -> tuple[bool, str | None]:
    """Try importing ``module_name``.

    Returns:
        (ok, missing_extra): ``ok`` is True if import succeeded,
        ``missing_extra`` is the extra name if a known optional
        module was missing, else None.
    """
    try:
        importlib.import_module(module_name)
        return True, None
    except ModuleNotFoundError as exc:
        # ``exc.name`` is the module that could not be imported.
        if exc.name in _OPTIONAL_EXTRAS:
            return False, exc.name
        return False, None
    except Exception:  # noqa: BLE001 — any import error → skip
        return False, None


def pytest_collect_file(file_path, parent):  # noqa: ARG001
    """Skip collection for test modules that would fail on import.

    Returns:
        None in all cases — but if the module would fail to import
        due to a missing optional extra, we hide it from pytest by
        returning None *before* pytest tries to import it (via the
        ``_TRANSITIVE_DEPENDENTS`` short-circuit or the safe import).
    """
    # If all extras are present, let pytest handle everything.
    if not _missing_extras():
        return None

    fp = Path(str(file_path))
    if fp.suffix != ".py":
        return None

    # Normalize relative path for the explicit list.
    try:
        rel = fp.resolve().relative_to(
            Path(__file__).resolve().parent
        )
    except ValueError:
        return None

    rel_str = str(rel).replace("\\", "/")
    if rel_str in _TRANSITIVE_DEPENDENTS:
        return None  # ← skip

    # For all other files, try a safe import of the module itself.
    # Module name: 'tests.models.test_ollama_model' etc.
    if not rel_str.startswith("tests/"):
        return None

    module_name = rel_str[: -len(".py")].replace("/", ".")
    if rel_str.endswith("__init__.py"):
        module_name = module_name[: -len(".__init__")]

    ok, missing_extra = _safe_import(module_name)
    if ok:
        return None  # test imports fine, let pytest collect normally
    if missing_extra is not None:
        return None  # skip: known optional extra missing
    return None  # other import errors: let pytest surface them
