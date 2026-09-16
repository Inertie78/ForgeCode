# tools/system/run_command.py

from __future__ import annotations

import asyncio
import shlex
from typing import Any

from pydantic import BaseModel, Field

from tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class RunCommandArgs(BaseModel):
    command: str = Field(
        ...,
        min_length=1,
        description="Commande à exécuter sans shell",
    )

    timeout: int = Field(
        default=30,
        ge=1,
        le=300,
        description="Timeout en secondes",
    )

    max_output: int = Field(
        default=8000,
        ge=1,
        description="Taille maximale de la sortie",
    )


# ============================================================================
# TOOL
# ============================================================================


class RunCommandTool(Tool):
    name = "run_command"

    description = (
        "Exécute une commande dans la sandbox "
        "sans utiliser de shell."
    )

    FORBIDDEN_TOKENS: frozenset[str] = frozenset(
        {
            "rm",
            "shutdown",
            "reboot",
            "halt",
            "poweroff",
            "mkfs",
            "mount",
            "umount",
        }
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Exécute une commande sans shell dans la sandbox."""

        try:
            args = RunCommandArgs(**kwargs)

        except Exception as exc:
            return self._error(
                f"Invalid arguments: {exc}",
            )

        sandbox = self.get_sandbox()

        if sandbox is None:
            return self._error(
                "RunCommandTool: sandbox is not initialized",
            )

        tokens = self._parse_command(
            args.command
        )

        if isinstance(tokens, ToolResult):
            return tokens

        security_error = self._validate_command(
            command=args.command,
            tokens=tokens,
        )

        if security_error is not None:
            return security_error

        process = await self._start_process(
            tokens=tokens,
            cwd=sandbox.root,
            command=args.command,
        )

        if isinstance(process, ToolResult):
            return process

        execution = await self._communicate(
            process=process,
            timeout=args.timeout,
            command=args.command,
            cwd=sandbox.root,
        )

        if isinstance(execution, ToolResult):
            return execution

        stdout, stderr = execution

        output = self._build_output(
            stdout=stdout,
            stderr=stderr,
        )

        output, truncated = self._truncate_output(
            output=output,
            max_output=args.max_output,
        )

        return self._build_result(
            command=args.command,
            returncode=process.returncode,
            output=output,
            truncated=truncated,
            timeout=args.timeout,
            cwd=sandbox.root,
        )

    # ------------------------------------------------------------------
    # PARSING
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_command(
        command: str,
    ) -> list[str] | ToolResult:
        """Transforme la commande utilisateur en arguments CLI."""

        try:
            tokens = shlex.split(command)

        except ValueError as exc:
            return RunCommandTool._error(
                f"Invalid command: {exc}",
            )

        if not tokens:
            return RunCommandTool._error(
                "Empty command",
            )

        return tokens

    # ------------------------------------------------------------------
    # SECURITY
    # ------------------------------------------------------------------

    @classmethod
    def _validate_command(
        cls,
        command: str,
        tokens: list[str],
    ) -> ToolResult | None:
        """
        Vérifie que la commande ne contient pas
        de binaire explicitement interdit.
        """

        command_names = {
            token.rsplit("/", 1)[-1]
            for token in tokens
            if token
        }

        forbidden = (
            command_names
            & cls.FORBIDDEN_TOKENS
        )

        if not forbidden:
            return None

        forbidden_names = sorted(
            forbidden
        )

        return cls._error(
            "Forbidden command: "
            + ", ".join(forbidden_names),
            metadata={
                "command": command,
                "forbidden": forbidden_names,
            },
        )

    # ------------------------------------------------------------------
    # PROCESS
    # ------------------------------------------------------------------

    @staticmethod
    async def _start_process(
        tokens: list[str],
        cwd: Any,
        command: str,
    ) -> asyncio.subprocess.Process | ToolResult:
        """Démarre le processus sans shell."""

        try:
            return await asyncio.create_subprocess_exec(
                *tokens,
                cwd=str(cwd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

        except FileNotFoundError as exc:
            return RunCommandTool._error(
                f"Command not found: {tokens[0]}",
                metadata={
                    "command": command,
                    "exception_type": type(exc).__name__,
                    "cwd": str(cwd),
                },
            )

        except PermissionError as exc:
            return RunCommandTool._error(
                f"Permission denied: {exc}",
                metadata={
                    "command": command,
                    "exception_type": type(exc).__name__,
                    "cwd": str(cwd),
                },
            )

        except OSError as exc:
            return RunCommandTool._error(
                str(exc),
                metadata={
                    "command": command,
                    "exception_type": type(exc).__name__,
                    "cwd": str(cwd),
                },
            )

        except Exception as exc:
            return RunCommandTool._error(
                str(exc),
                metadata={
                    "command": str(command),
                    "exception_type": type(exc).__name__,
                    "cwd": str(cwd),
                },
            )

    # ------------------------------------------------------------------
    # COMMUNICATION
    # ------------------------------------------------------------------

    @staticmethod
    async def _communicate(
        process: asyncio.subprocess.Process,
        timeout: int,
        command: str,
        cwd: Any,
    ) -> tuple[bytes, bytes] | ToolResult:
        """Attend la fin du processus avec timeout."""

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout,
            )

        except asyncio.TimeoutError:
            await RunCommandTool._terminate_process(
                process
            )

            return RunCommandTool._error(
                f"Command timed out after {timeout}s",
                metadata={
                    "command": command,
                    "timeout": timeout,
                    "returncode": process.returncode,
                    "cwd": str(cwd),
                },
            )

        except Exception as exc:
            await RunCommandTool._terminate_process(
                process
            )

            return RunCommandTool._error(
                str(exc),
                metadata={
                    "command": command,
                    "exception_type": type(exc).__name__,
                    "cwd": str(cwd),
                },
            )

        return (
            stdout or b"",
            stderr or b"",
        )

    @staticmethod
    async def _terminate_process(
        process: asyncio.subprocess.Process,
    ) -> None:
        """Termine proprement un processus interrompu."""

        try:
            process.kill()

        except ProcessLookupError:
            return

        try:
            await process.communicate()

        except Exception:
            pass

    # ------------------------------------------------------------------
    # OUTPUT
    # ------------------------------------------------------------------

    @staticmethod
    def _build_output(
        stdout: bytes,
        stderr: bytes,
    ) -> str:
        """Construit la sortie combinée."""

        out = stdout.decode(
            "utf-8",
            errors="replace",
        )

        err = stderr.decode(
            "utf-8",
            errors="replace",
        )

        if not err:
            return out

        if not out:
            return "[stderr]\n" + err

        return (
            out
            + "\n[stderr]\n"
            + err
        )

    @staticmethod
    def _truncate_output(
        output: str,
        max_output: int,
    ) -> tuple[str, bool]:
        """Limite la taille de la sortie."""

        if len(output) <= max_output:
            return output, False

        return (
            output[:max_output]
            + "\n...[truncated]...",
            True,
        )

    # ------------------------------------------------------------------
    # RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _build_result(
        command: str,
        returncode: int | None,
        output: str,
        truncated: bool,
        timeout: int,
        cwd: Any,
    ) -> ToolResult:
        """Construit le résultat final."""

        success = returncode == 0

        error = None

        if not success:
            error = (
                "Command exited with return code "
                f"{returncode}"
            )

        return ToolResult(
            success=success,
            output=output,
            error=error,
            metadata={
                "command": command,
                "returncode": returncode,
                "timeout": timeout,
                "truncated": truncated,
                "cwd": str(cwd),
            },
        )

    # ------------------------------------------------------------------
    # ERROR
    # ------------------------------------------------------------------

    @staticmethod
    def _error(
        message: str,
        metadata: dict[str, Any] | None = None,
    ) -> ToolResult:
        """Construit un ToolResult d'erreur uniforme."""

        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata=metadata or {},
        )
