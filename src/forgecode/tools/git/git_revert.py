# tools/git/git_revert.py

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult

# ============================================================================
# ARGUMENTS
# ============================================================================

class GitRevertArgs(BaseModel):
    path: str = Field(
        default=".",
        description=(
            "Chemin relatif dans la sandbox où exécuter git revert"
        ),
    )


    file: str | None = Field(
        default=None,
        description=(
            "Fichier à restaurer. Si None, revert complet vers HEAD."
        ),
    )


# ============================================================================
# TOOL
# ============================================================================

class GitRevertTool(Tool):
    name = "git_revert"


    description = (
        "Annule les modifications non committées "
        "(fichier ou workspace complet)."
    )

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Restaure un fichier ou le workspace vers HEAD."""

        args = GitRevertArgs(**kwargs)

        sandbox_result = self._get_sandbox()

        if isinstance(sandbox_result, ToolResult):
            return sandbox_result

        sandbox = sandbox_result

        cwd_result = self._resolve_workspace(
            sandbox=sandbox,
            path=args.path,
        )

        if isinstance(cwd_result, ToolResult):
            return cwd_result

        cwd = cwd_result

        run_cmd_result = self._get_run_command()

        if isinstance(run_cmd_result, ToolResult):
            return run_cmd_result

        run_cmd = run_cmd_result

        if args.file:
            return await self._restore_file(
                sandbox=sandbox,
                run_cmd=run_cmd,
                cwd=cwd,
                path=args.path,
                file=args.file,
            )

        return await self._restore_workspace(
            run_cmd=run_cmd,
            cwd=cwd,
            path=args.path,
        )

    # ------------------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------------------

    def _get_sandbox(self) -> Any | ToolResult:
        """Retourne la sandbox courante."""

        sandbox = self.get_sandbox()

        if sandbox is None:
            return self._error(
                "Sandbox not initialized for git_revert",
            )

        return sandbox

    def _get_run_command(self) -> Any | ToolResult:
        """Récupère le tool run_command depuis le registry."""

        context = self.context

        if context is None:
            return self._error(
                "Context not initialized for git_revert",
            )

        registry = getattr(
            context,
            "registry",
            None,
        )

        if registry is None:
            return self._error(
                "Tool registry not initialized for git_revert",
            )

        try:
            run_cmd = registry.get("run_command")

        except Exception as exc:
            return self._error(
                f"Unable to get run_command tool: {exc}",
            )

        if run_cmd is None:
            return self._error(
                "run_command tool not found",
            )

        return run_cmd

    # ------------------------------------------------------------------
    # PATH
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_workspace(
        sandbox: Any,
        path: str,
    ) -> Any | ToolResult:
        """Résout et valide le workspace Git."""

        try:
            cwd = sandbox.resolve(path)

        except SandboxError as exc:
            return GitRevertTool._error(
                str(exc),
                metadata={"path": path},
            )

        except Exception as exc:
            return GitRevertTool._error(
                f"Failed to resolve git path: {exc}",
                metadata={"path": path},
            )

        if not cwd.exists():
            return GitRevertTool._error(
                f"Git path not found: {path}",
                metadata={"path": path},
            )

        if not cwd.is_dir():
            return GitRevertTool._error(
                f"Git path is not a directory: {path}",
                metadata={"path": path},
            )

        return cwd

    @staticmethod
    def _resolve_file(
        sandbox: Any,
        cwd: Any,
        file: str,
    ) -> str | ToolResult:
        """Résout le fichier et retourne son chemin relatif au workspace."""

        try:
            file_path = sandbox.resolve(file)

        except SandboxError as exc:
            return GitRevertTool._error(
                str(exc),
                metadata={"file": file},
            )

        except Exception as exc:
            return GitRevertTool._error(
                f"Failed to resolve file: {exc}",
                metadata={"file": file},
            )

        try:
            relative_file = file_path.relative_to(cwd)

        except ValueError:
            return GitRevertTool._error(
                (
                    f"File '{file}' is outside the selected "
                    f"workspace path '{cwd}'"
                ),
                metadata={
                    "file": file,
                    "cwd": str(cwd),
                },
            )

        return str(relative_file)

    # ------------------------------------------------------------------
    # FILE RESTORE
    # ------------------------------------------------------------------

    @staticmethod
    async def _restore_file(
        sandbox: Any,
        run_cmd: Any,
        cwd: Any,
        path: str,
        file: str,
    ) -> ToolResult:
        """Restaure un fichier vers sa version HEAD."""

        git_file = GitRevertTool._resolve_file(
            sandbox=sandbox,
            cwd=cwd,
            file=file,
        )

        if isinstance(git_file, ToolResult):
            return git_file

        command = f'git restore -- "{git_file}"'

        result = await run_cmd.run(
            command=command,
            timeout=10,
            cwd=str(cwd),
        )

        if not isinstance(result, ToolResult):
            return GitRevertTool._error(
                "run_command returned an invalid result",
                metadata={
                    "path": path,
                    "file": file,
                },
            )

        if not result.success:
            return GitRevertTool._error(
                result.error or "git restore failed",
                metadata={
                    "path": path,
                    "file": file,
                },
            )

        return ToolResult(
            success=True,
            output=f"File restored: {file}",
            error=None,
            metadata={
                "path": path,
                "file": file,
                "cwd": str(cwd),
            },
        )

    # ------------------------------------------------------------------
    # WORKSPACE RESTORE
    # ------------------------------------------------------------------

    @staticmethod
    async def _restore_workspace(
        run_cmd: Any,
        cwd: Any,
        path: str,
    ) -> ToolResult:
        """Restaure le workspace complet vers HEAD."""

        result = await run_cmd.run(
            command="git reset --hard HEAD",
            timeout=10,
            cwd=str(cwd),
        )

        if not isinstance(result, ToolResult):
            return GitRevertTool._error(
                "run_command returned an invalid result",
                metadata={"path": path},
            )

        if not result.success:
            return GitRevertTool._error(
                result.error or "git reset --hard HEAD failed",
                metadata={"path": path},
            )

        return ToolResult(
            success=True,
            output="Workspace restored to HEAD",
            error=None,
            metadata={
                "path": path,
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
        """Construit un ToolResult d'échec uniforme."""

        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata=metadata or {},
        )
