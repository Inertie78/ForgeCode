# benchmarks/agentic/workflow_orch/generator.py

"""Génération de tests pytest par défaut à partir de `expected`."""

from __future__ import annotations

from typing import Any


def _build_default_tests(task: dict[str, Any], code: str) -> str:
    """
    Génère des tests pytest basiques à partir de expected.

    Supporte :
        - function_name  : fonction top-level
        - class_name     : classe top-level
        - method_name    : méthode dans une classe (nécessite class_name)
    """
    expected = task.get("expected", {}) or {}
    function_name = expected.get("function_name", "")
    class_name = expected.get("class_name", "")
    method_name = expected.get("method_name", "")

    lines = ["from solution import *"]

    # Cas 1 : méthode dans une classe
    if class_name and method_name:
        lines.append(f"def test_{class_name}_{method_name}_exists():")
        lines.append(f"    instance = {class_name}()")
        lines.append(
            f"    assert callable(getattr(instance, '{method_name}', None))"
        )
        return "\n".join(lines)

    # Cas 2 : classe seule
    if class_name:
        lines.append(f"def test_{class_name}_exists():")
        lines.append(f"    assert {class_name} is not None")
        return "\n".join(lines)

    # Cas 3 : fonction top-level
    if function_name:
        lines.append(f"def test_{function_name}_exists():")
        lines.append(f"    assert callable({function_name})")
        return "\n".join(lines)

    # Cas 4 : rien de spécifié
    lines.append("def test_imports():")
    lines.append("    pass")
    return "\n".join(lines)
