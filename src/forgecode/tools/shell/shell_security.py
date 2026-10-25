# tools/shell/shell_security.py

"""Shell command validation.

Defense in depth:
- Whitelist of allowed commands (first token).
- Blacklist of dangerous subcommand patterns (find -exec, git clean, etc.).
- Forbidden shell metacharacters (; && || | > < backtick $( ) which
  prevent compound commands and arbitrary redirections.
- Forbidden absolute paths in arguments (/etc, /root, /sys, /proc,
  /boot, /dev, ~/.ssh, ~/.gnupg).

Note: this is a *surface* filter. The real security boundary is the
sandbox (workspace root). This module only prevents accidental and
trivial destructive commands emitted by an LLM.
"""

from __future__ import annotations

import re
import shlex
from typing import Any, List

from forgecode.tools.base_tool import Tool, ToolResult


# ---------------------------------------------------------------------------
# HELPERS MODULE-LEVEL (purs, testables unitairement)
# ---------------------------------------------------------------------------

def _check_metachars(command: str, forbidden: tuple[str, ...]) -> bool:
    """True si aucun métacaractère interdit n'est présent."""
    return not any(meta in command for meta in forbidden)


def _check_whitelist(command: str, allowed: frozenset[str]) -> bool:
    """True si la première commande est dans la whitelist."""
    try:
        parts = shlex.split(command)
    except ValueError:
        return False
    if not parts:
        return False
    cmd = parts[0].lower().split("/")[-1]
    return cmd in allowed


def _check_dangerous_patterns(
    command: str,
    patterns: tuple[str, ...],
) -> bool:
    """True si aucun pattern dangereux n'est trouvé."""
    return not any(re.search(pattern, command) for pattern in patterns)


def _check_forbidden_paths(
    command: str,
    forbidden_paths: re.Pattern[str],
) -> bool:
    """True si aucun chemin interdit n'est référencé."""
    return not forbidden_paths.search(command)


# ---------------------------------------------------------------------------
# VALIDATOR
# ---------------------------------------------------------------------------

class ShellSecurity:
    """Static validator for shell commands."""

    # ------------------------------------------------------------------
    # Whitelist
    # ------------------------------------------------------------------

    ALLOWED_COMMANDS: frozenset[str] = frozenset({
        "ls", "pwd", "cat", "head", "tail", "grep", "find",
        "echo", "mkdir", "touch", "wc", "sort", "uniq",
        "python", "python3", "pip", "pip3",
        "npm", "yarn", "cargo", "go", "rustc",
        "gcc", "clang", "make", "cmake",
        "git", "tar", "unzip", "zip", "gzip", "gunzip",
        "less", "more", "date", "whoami", "hostname", "uname",
        "df", "du", "ps", "top", "htop",
    })

    # ------------------------------------------------------------------
    # Forbidden shell metacharacters
    # ------------------------------------------------------------------

    FORBIDDEN_METACHARS: tuple[str, ...] = (
        ";", "&&", "||", "|", ">", "<", "`", "$", "$(",
    )

    # ------------------------------------------------------------------
    # Dangerous subcommands even inside whitelisted commands
    # ------------------------------------------------------------------

    DANGEROUS_SUBCOMMANDS: tuple[str, ...] = (
        r"find\s+.*-exec",
        r"find\s+.*-delete",
        r"find\s+.*-ok",
        r"git\s+clean",
        r"git\s+push\s+--force",
        r"git\s+push\s+-f\b",
        r"git\s+reset\s+--hard",
        r"git\s+checkout\s+--\s+\.",
        r"cp\s+.*\s+/(?:etc|root|sys|proc|boot|dev)/",
        r"mv\s+.*\s+/(?:etc|root|sys|proc|boot|dev)/",
        r"chmod\s+.*\s+/(?:etc|root|sys|proc|boot|dev)/",
        r"chown\s+.*\s+/(?:etc|root|sys|proc|boot|dev)/",
        r"\bcurl\b.*\|\s*(?:bash|sh|zsh)",
        r"\bwget\b.*\|\s*(?:bash|sh|zsh)",
    )

    # ------------------------------------------------------------------
    # Forbidden paths in arguments
    # ------------------------------------------------------------------

    FORBIDDEN_PATHS: re.Pattern[str] = re.compile(
        r"(?:^|\s)"
        r"(?:/etc/|/root/|/sys/|/proc/|/boot/|/dev/"
        r"|~/\.ssh/|~/\.gnupg/|~/\.aws/|~/\.config/gh/)"
    )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @classmethod
    def validate(cls, command: str) -> bool:
        """Return True iff `command` passes every check.

        A command is rejected if:
        - it is empty or whitespace-only
        - it contains a forbidden shell metacharacter
        - it cannot be parsed by shlex
        - its first token is not in the whitelist
        - it contains a dangerous subcommand pattern
        - it references a forbidden absolute path
        """
        if not command or not command.strip():
            return False

        if not _check_metachars(command, cls.FORBIDDEN_METACHARS):
            return False

        if not _check_whitelist(command, cls.ALLOWED_COMMANDS):
            return False

        if not _check_dangerous_patterns(command, cls.DANGEROUS_SUBCOMMANDS):
            return False

        if not _check_forbidden_paths(command, cls.FORBIDDEN_PATHS):
            return False

        return True

    @classmethod
    def sanitize(cls, command: str) -> str:
        """Return a cleaned command, or "" if it cannot be made safe.

        Removes forbidden shell metacharacters, then revalidates.
        If the cleaned command is still unsafe, returns "".
        """
        if not command or not command.strip():
            return ""

        # Retirer les métacaractères shell
        cleaned = command
        for meta in cls.FORBIDDEN_METACHARS:
            cleaned = cleaned.replace(meta, "")

        # Retirer les espaces multiples (cosmétique)
        cleaned = " ".join(cleaned.split())

        # Revalider après nettoyage
        if cls.validate(cleaned):
            return cleaned

        return ""

    @classmethod
    def get_forbidden_commands(cls) -> List[str]:
        """Kept for backward compatibility: no dedicated blacklist.

        A command is 'forbidden' if it is not in the whitelist.
        This helper returns the complement as a diagnostic hint.
        """
        common_dangerous = {
            "rm", "rmdir", "del", "format", "mkfs", "dd", "shred",
            "wipe", "kill", "pkill", "killall", "chmod", "chown",
            "sudo", "su", "passwd", "shutdown", "reboot", "init",
            "systemctl", "service",
        }
        return sorted(common_dangerous)

    @classmethod
    def get_allowed_commands(cls) -> List[str]:
        """Return the whitelist as a sorted list."""
        return sorted(cls.ALLOWED_COMMANDS)


# ---------------------------------------------------------------------------
# TOOL WRAPPER
# ---------------------------------------------------------------------------

class ShellSecurityTool(Tool):
    """Tool wrapper around ShellSecurity."""

    name = "shell_security"
    description = "Check and validate shell command security."

    async def run(self, **kwargs: Any) -> ToolResult:
        action = kwargs.get("action", "validate")

        if action == "list_forbidden":
            return ToolResult(
                success=True,
                output=ShellSecurity.get_forbidden_commands(),
                metadata={"action": "list_forbidden"},
            )

        if action == "list_allowed":
            return ToolResult(
                success=True,
                output=ShellSecurity.get_allowed_commands(),
                metadata={"action": "list_allowed"},
            )

        command = kwargs.get("command", "")
        if not command:
            return ToolResult(
                success=False,
                output=None,
                error="Command is required",
            )

        if action == "validate":
            is_valid = ShellSecurity.validate(command)
            return ToolResult(
                success=is_valid,
                output={"valid": is_valid, "command": command},
                error=None if is_valid else "Command is not safe",
            )

        if action == "sanitize":
            sanitized = ShellSecurity.sanitize(command)
            if sanitized:
                return ToolResult(
                    success=True,
                    output={"original": command, "sanitized": sanitized},
                    metadata={"action": "sanitize"},
                )
            return ToolResult(
                success=False,
                output=None,
                error="Command could not be sanitized",
            )

        return ToolResult(
            success=False,
            output=None,
            error=f"Unknown action: {action}",
        )
