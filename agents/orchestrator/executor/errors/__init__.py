# agents/orchestrator/executor/errors/__init__.py

"""
Détecteurs d'erreur pour l'executor.

Exports:
    - result_has_error           : détection générique
    - result_has_execution_error : erreur technique
    - edit_has_failed            : échec d'édition
    - did_test_fail            : échec de test
"""

from .edit_error_detector import edit_has_failed
from .error_detector import result_has_error
from .execution_error_detector import result_has_execution_error
from .failure_detector import did_test_fail


__all__ = [
    "edit_has_failed",
    "result_has_error",
    "result_has_execution_error",
    "did_test_fail",
]
