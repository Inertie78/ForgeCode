# chat/ui/state_factory/_common.py

"""Common helpers (safe access, snippets, git branch)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Callable


def _safe_get(obj: Any, attr: str, default: Any = None) -> Any:
    """Safe ``getattr``: return default if ``obj`` is None or attr missing.

    Args:
        obj: Any object (may be None).
        attr: Attribute name.
        default: Fallback value.

    Returns:
        The attribute value, or ``default``.
    """
    if obj is None:
        return default
    return getattr(obj, attr, default)


def _extract_snippet(kind: str, data: dict[str, Any]) -> str:
    """Extract a short snippet from an event (legacy + bus kinds).

    Args:
        kind: Event kind (e.g. "step_started").
        data: Event payload.

    Returns:
        A short human-readable snippet, or "".
    """
    extractors: dict[str, Callable[[dict[str, Any]], str]] = {
        # Legacy (ShortTermMemory)
        "thought": lambda d: str(d.get("thought", "")).strip(),
        "action": lambda d: str(d.get("action", "")).strip(),
        "observation": lambda d: str(d.get("result", "")).strip(),
        "tool_result": lambda d: f"{d.get('tool')} -> {str(d.get('result'))[:60]}",
        "patch": lambda d: "(patch diff)",
        "final_answer": lambda d: str(d.get("answer", "")).strip(),
        # Bus (AgentEventBus)
        "step_started": lambda d: f"{d.get('step_type', '?')} -> {d.get('tool', '-')}",
        "step_completed": lambda d: f"{d.get('step_type', '?')} OK",
        "step_failed": lambda d: (
            f"{d.get('step_type', '?')} FAILED: "
            f"{str(d.get('error', ''))[:60]}"
        ),
        "tool_invoked": lambda d: str(d.get("tool", "")).strip(),
        "patch_applied": lambda d: f"{d.get('step_type', '?')} applied",
        "review_rejected": lambda d: "rejected -> debugger",
        "test_failed": lambda d: "tests failed -> debugger",
        "plan_started": lambda d: f"{d.get('count', '?')} steps",
        "plan_completed": lambda d: str(d.get("reason", "done")),
        "plan_failed": lambda d: f"FAILED: {str(d.get('error', ''))[:60]}",
    }
    extractor = extractors.get(kind)
    if extractor is None:
        return ""
    try:
        return extractor(data)
    except Exception:
        return ""


def _get_git_branch(workspace_root: str | None) -> str | None:
    """Return the current git branch of the workspace, or None.

    Args:
        workspace_root: Workspace root path (str) or None.

    Returns:
        Branch name, or None if not a git repo / git absent / timeout.
    """
    if not workspace_root:
        return None

    root = str(workspace_root)

    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            stderr=subprocess.DEVNULL,
            timeout=1.0,
            text=True,
        )
        branch = out.strip()
        if branch and branch != "HEAD":
            return branch
    except (subprocess.SubprocessError, OSError, FileNotFoundError):
        pass

    try:
        head = Path(root) / ".git" / "HEAD"
        if head.is_file():
            content = head.read_text().strip()
            if content.startswith("ref: refs/heads/"):
                return content.removeprefix("ref: refs/heads/")
            return content[:7] if content else None
    except Exception:  # noqa: BLE001
        pass

    return None
