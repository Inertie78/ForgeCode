# chat/ui/state_factory/__init__.py

"""Package state_factory — factory and refreshers for UI panels.

Re-exports the public API so that existing imports keep working::

    from forgecode.chat.ui.state_factory import (
        build_ui_state, refresh_model_panel, ...
    )

The implementation is split into small modules for maintainability:

    - _common  : _safe_get, _extract_snippet, _get_git_branch
    - _model   : _build_model_panel, refresh_model_panel
    - _memory  : refresh_memory_and_timeline
    - _context : refresh_context_panel
    - _tools   : refresh_tools_panel
    - _status  : refresh_status_panel
    - _patch   : refresh_patch_panel
    - _build   : build_ui_state
"""

from ._build import build_ui_state
from ._context import refresh_context_panel
from ._memory import refresh_memory_and_timeline
from ._model import refresh_model_panel
from ._patch import refresh_patch_panel
from ._status import refresh_status_panel
from ._tools import refresh_tools_panel

__all__ = [
    "build_ui_state",
    "refresh_context_panel",
    "refresh_memory_and_timeline",
    "refresh_model_panel",
    "refresh_patch_panel",
    "refresh_status_panel",
    "refresh_tools_panel",
]
