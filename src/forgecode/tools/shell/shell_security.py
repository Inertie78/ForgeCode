# tools/shell/shell_security.py

from __future__ import annotations

import re
from typing import List, Any

from forgecode.tools.base_tool import Tool, ToolResult


class ShellSecurity:
    """
    Sécurité pour les commandes shell.
    """

    # Commandes interdites
    FORBIDDEN_COMMANDS = {
        "rm",
        "rmdir",
        "del",
        "format",
        "mkfs",
        "dd",
        "shred",
        "wipe",
        "kill",
        "pkill",
        "killall",
        "chmod",
        "chown",
        "sudo",
        "su",
        "passwd",
        "shutdown",
        "reboot",
        "init",
        "systemctl",
        "service",
    }

    # Patterns dangereux
    DANGEROUS_PATTERNS = [
        r"rm\s+-rf\s+/",
        r"rm\s+-rf\s+~",
        r">\s*/dev/",
        r":\s*\(\)\s*{",
        r"curl.*\|.*sh",
        r"wget.*\|.*sh",
        r"eval\s+",
        r"exec\s+",
    ]

    # Commandes autorisées (whitelist)
    ALLOWED_COMMANDS = {
        "ls",
        "cd",
        "pwd",
        "cat",
        "head",
        "tail",
        "grep",
        "find",
        "echo",
        "mkdir",
        "touch",
        "mv",
        "cp",
        "python",
        "python3",
        "pip",
        "pip3",
        "npm",
        "yarn",
        "cargo",
        "go",
        "rustc",
        "gcc",
        "clang",
        "make",
        "cmake",
        "git",
        "curl",
        "wget",
        "tar",
        "unzip",
        "zip",
        "gzip",
        "gunzip",
        "less",
        "more",
        "sort",
        "uniq",
        "wc",
        "date",
        "whoami",
        "hostname",
        "uname",
        "df",
        "du",
        "ps",
        "top",
        "htop",
    }

    @classmethod
    def validate(cls, command: str) -> bool:
        """
        Valide qu'une commande est sûre à exécuter.

        Returns:
            True si la commande est sûre, False sinon
        """
        if not command or not command.strip():
            return False

        # Vérifier les commandes interdites
        parts = command.strip().split()
        if not parts:
            return False

        cmd = parts[0].lower()
        # Enlever les chemins (./my_script)
        cmd = cmd.split("/")[-1]

        # Vérifier la whitelist
        if cmd not in cls.ALLOWED_COMMANDS:
            return False

        # Vérifier les patterns dangereux
        for pattern in cls.DANGEROUS_PATTERNS:
            if re.search(pattern, command):
                return False

        return True

    @classmethod
    def sanitize(cls, command: str) -> str:
        """
        Nettoie une commande pour la rendre plus sûre.

        Returns:
            Commande nettoyée ou chaîne vide si non valide
        """
        if not cls.validate(command):
            return ""

        # Limiter les caractères dangereux
        forbidden_chars = ["&", ";", "|", "`", "$", "(", ")", "<", ">"]
        for char in forbidden_chars:
            if char in command:
                command = command.replace(char, "")

        return command

    @classmethod
    def get_forbidden_commands(cls) -> List[str]:
        """Retourne la liste des commandes interdites."""
        return list(cls.FORBIDDEN_COMMANDS)

    @classmethod
    def get_allowed_commands(cls) -> List[str]:
        """Retourne la liste des commandes autorisées."""
        return list(cls.ALLOWED_COMMANDS)


class ShellSecurityTool(Tool):
    """
    Tool pour gérer la sécurité des commandes shell.
    """

    name = "shell_security"
    description = "Check and validate shell command security."

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Valide la sécurité d'une commande.

        Args:
            command: Commande à valider
            action: Action à effectuer (validate, sanitize, list_forbidden, list_allowed)
        """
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
