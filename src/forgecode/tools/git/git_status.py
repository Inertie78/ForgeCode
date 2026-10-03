# tools/git/git_status.py

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class GitStatusArgs(BaseModel):
    path: str = Field(
        default=".",
        description=(
            "Chemin relatif dans la sandbox où exécuter git status"
        ),
    )


# ============================================================================
# TOOL
# ============================================================================


class GitStatusTool(Tool):
    name = "git_status"

    description = (
        "Retourne l'état du repository Git "
        "(fichiers modifiés, ajoutés, supprimés)."
    )

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Retourne l'état Git du répertoire demandé."""

        args = GitStatusArgs(**kwargs)

        sandbox_result = self._get_sandbox()

        if isinstance(sandbox_result, ToolResult):
            return sandbox_result

        sandbox = sandbox_result

        context_result = self._get_context()

        if isinstance(context_result, ToolResult):
            return context_result

        context = context_result

        cwd_result = self._resolve_path(
            sandbox=sandbox,
            path=args.path,
        )

        if isinstance(cwd_result, ToolResult):
            return cwd_result

        cwd = cwd_result

        command_result = self._get_run_command(context)

        if isinstance(command_result, ToolResult):
            return command_result

        run_command = command_result

        result = await self._execute_status(
            run_command=run_command,
            cwd=cwd,
            path=args.path,
        )

        if not result.success:
            return result

        return self._build_result(
            result=result,
            path=args.path,
        )

    # ------------------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------------------

    def _get_context(self) -> Any | ToolResult:
        """Retourne le contexte du tool."""

        if self.context is None:
            return self._error(
                "Context not initialized for git_status",
            )

        return self.context

    def _get_sandbox(self) -> Any | ToolResult:
        """Retourne la sandbox configurée."""

        sandbox = self.get_sandbox()

        if sandbox is None:
            return self._error(
                "Sandbox not initialized for git_status",
            )

        return sandbox

    # ------------------------------------------------------------------
    # PATH
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_path(
        sandbox: Any,
        path: str,
    ) -> Any | ToolResult:
        """Résout et valide le répertoire Git."""

        try:
            cwd = sandbox.resolve(path)

        except SandboxError as exc:
            return GitStatusTool._error(
                str(exc),
                metadata={"path": path},
            )

        except Exception as exc:
            return GitStatusTool._error(
                f"Failed to resolve git path: {exc}",
                metadata={"path": path},
            )

        if not cwd.exists():
            return GitStatusTool._error(
                f"Git path not found: {path}",
                metadata={"path": path},
            )

        if not cwd.is_dir():
            return GitStatusTool._error(
                f"Git path is not a directory: {path}",
                metadata={"path": path},
            )

        return cwd

    # ------------------------------------------------------------------
    # REGISTRY
    # ------------------------------------------------------------------

    @staticmethod
    def _get_run_command(context: Any) -> Any | ToolResult:
        """Récupère le tool run_command depuis le registry."""

        registry = getattr(context, "registry", None)

        if registry is None:
            return GitStatusTool._error(
                "Tool registry not initialized for git_status",
            )

        try:
            run_command = registry.get("run_command")

        except Exception as exc:
            return GitStatusTool._error(
                f"Unable to get run_command tool: {exc}",
            )

        if run_command is None:
            return GitStatusTool._error(
                "run_command tool not found",
            )

        return run_command

    # ------------------------------------------------------------------
    # GIT
    # ------------------------------------------------------------------

    @staticmethod
    async def _execute_status(
        run_command: Any,
        cwd: Any,
        path: str,
    ) -> ToolResult:
        """Exécute git status via run_command."""

        try:
            result = await run_command.run(
                command="git status --porcelain",
                timeout=10,
                max_output=4000,
                path=path,
            )

        except Exception as exc:
            return GitStatusTool._error(
                f"git status execution failed: {exc}",
                metadata={
                    "path": path,
                    "cwd": str(cwd),
                },
            )

        if not isinstance(result, ToolResult):
            return GitStatusTool._error(
                "run_command returned an invalid result",
                metadata={
                    "path": path,
                },
            )

        return result

    # ------------------------------------------------------------------
    # PARSING
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_status(output: Any) -> list[dict[str, str]]:
        """Parse la sortie git status --porcelain."""

        if not isinstance(output, str):
            return []

        changes: list[dict[str, str]] = []

        for line in output.splitlines():
            change = GitStatusTool._parse_status_line(line)

            if change is not None:
                changes.append(change)

        return changes

    @staticmethod
    def _parse_status_line(
        line: str,
    ) -> dict[str, str] | None:
        """Parse une ligne du format porcelain."""

        if not line.strip():
            return None

        status = line[:2].strip()
        file = line[3:].strip()

        return {
            "status": status,
            "file": file,
        }

    # ------------------------------------------------------------------
    # RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _build_result(
        result: ToolResult,
        path: str,
    ) -> ToolResult:
        """Construit le résultat standardisé."""

        changes = GitStatusTool._parse_status(
            result.output,
        )

        return ToolResult(
            success=True,
            output=changes,
            error=None,
            metadata={
                "path": path,
                "count": len(changes),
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
        """Construit un ToolResult d'erreur."""

        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata=metadata or {},
        )
