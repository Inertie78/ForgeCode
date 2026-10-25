# agents/orchestrator/executor/logger/__init__.py

"""Package logger — logging helpers for the executor.

Re-exports the public API so that existing imports keep working::

    from forgecode.agents.orchestrator.executor.logger import (
        log_start, log_step, log_step_result, ...
    )

The implementation is split into small modules for maintainability:

    - _publish  : _publish, safe_log, safe_json_dump
    - _path     : _extract_path_from_*, _extract_diff_from_result
    - _plan     : log_start, log_finish, log_complete
    - _step     : log_step, log_step_result
    - _failure  : log_review_rejected, log_test_failed
"""

from ._failure import log_review_rejected, log_test_failed
from ._plan import log_complete, log_finish, log_start
from ._publish import safe_json_dump, safe_log
from ._step import log_step, log_step_result

__all__ = [
    "log_complete",
    "log_finish",
    "log_review_rejected",
    "log_start",
    "log_step",
    "log_step_result",
    "log_test_failed",
    "safe_json_dump",
    "safe_log",
]
