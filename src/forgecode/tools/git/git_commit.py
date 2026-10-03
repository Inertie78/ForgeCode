# tools/git/git_commit.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class GitCommitArgs(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        description="Message du commit",
    )

    path: str = Field(
        default=".",
        description="Chemin relatif dans la sandbox",
    )


# ============================================================================
# TOOL
# ============================================================================


class GitCommitTool(Tool):
    name = "git_commit"

    description = (
        "Ajoute tous les changements et crée un commit Git "
        "dans la sandbox."
    )

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Ajoute les changements et crée un commit.

        La méthode reste volontairement courte :
        chaque étape complexe est déléguée à une méthode privée.
        """

        args = GitCommitArgs(**kwargs)

        cwd_result = self._resolve_git_directory(args.path)

        if isinstance(cwd_result, ToolResult):
            return cwd_result

        cwd = cwd_result

        registry_result = self._get_registry()

        if isinstance(registry_result, ToolResult):
            return registry_result

        registry = registry_result

        check_result = await self._check_repository(
            registry=registry,
            cwd=cwd,
        )

        if not check_result.success:
            return check_result

        add_result = await self._stage_changes(
            registry=registry,
            cwd=cwd,
        )

        if not add_result.success:
            return add_result

        staged_result = await self._check_staged_changes(
            registry=registry,
            cwd=cwd,
            path=args.path,
        )

        if not staged_result.success:
            return staged_result

        commit_result = await self._create_commit(
            registry=registry,
            cwd=cwd,
            message=args.message,
            path=args.path,
        )

        if not commit_result.success:
            return commit_result

        commit_hash = await self._get_commit_hash(
            registry=registry,
            cwd=cwd,
        )

        return self._success_result(
            message=args.message,
            path=args.path,
            cwd=cwd,
            commit_hash=commit_hash,
        )

    # ------------------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------------------

    def _get_registry(self) -> Any | ToolResult:
        """Retourne le registry du contexte."""

        context = self.context

        if context is None:
            return self._error(
                "GitCommitTool: context not initialized",
            )

        registry = getattr(context, "registry", None)

        if registry is None:
            return self._error(
                "GitCommitTool: registry not initialized",
            )

        return registry

    # ------------------------------------------------------------------
    # PATH
    # ------------------------------------------------------------------

    def _resolve_git_directory(
        self,
        path: str,
    ) -> Path | ToolResult:
        """Résout et valide le répertoire Git."""

        sandbox = self.get_sandbox()

        if sandbox is None:
            return self._error(
                "GitCommitTool: sandbox not initialized",
            )

        try:
            cwd = sandbox.resolve(path)

        except SandboxError as exc:
            return self._error(str(exc))

        except Exception as exc:
            return self._error(
                f"Failed to resolve git path: {exc}",
            )

        if not cwd.exists():
            return self._error(
                f"Git path not found: {path}",
            )

        if not cwd.is_dir():
            return self._error(
                f"Git path is not a directory: {path}",
            )

        return cwd

    # ------------------------------------------------------------------
    # REPOSITORY
    # ------------------------------------------------------------------

    async def _check_repository(
        self,
        registry: Any,
        cwd: Path,
    ) -> ToolResult:
        """Vérifie que le répertoire appartient à un dépôt Git."""

        result = await self._run_git(
            registry=registry,
            command="git rev-parse --show-toplevel",
            cwd=cwd,
        )

        if result.success:
            return result

        return self._error(
            "Not a Git repository: "
            f"{result.error or 'unknown error'}",
            metadata={
                "cwd": str(cwd),
            },
        )

    # ------------------------------------------------------------------
    # STAGE
    # ------------------------------------------------------------------

    async def _stage_changes(
        self,
        registry: Any,
        cwd: Path,
    ) -> ToolResult:
        """Ajoute tous les changements au staging area."""

        result = await self._run_git(
            registry=registry,
            command="git add -A",
            cwd=cwd,
        )

        if result.success:
            return result

        return self._error(
            "git add failed: "
            f"{result.error or 'unknown error'}",
            metadata={
                "cwd": str(cwd),
            },
        )

    # ------------------------------------------------------------------
    # STAGED CHECK
    # ------------------------------------------------------------------

    async def _check_staged_changes(
        self,
        registry: Any,
        cwd: Path,
        path: str,
    ) -> ToolResult:
        """
        Vérifie qu'il existe des changements staged.

        git diff --cached --quiet :
            0 = aucun changement
            1 = changements présents
            >1 = erreur
        """

        result = await self._run_git(
            registry=registry,
            command="git diff --cached --quiet",
            cwd=cwd,
        )

        returncode = result.metadata.get("returncode")

        if result.success and returncode == 0:
            return self._error(
                "Nothing to commit: working tree is clean.",
                metadata={
                    "path": path,
                    "reason": "nothing_to_commit",
                },
            )

        if returncode is not None and returncode > 1:
            return self._error(
                "Failed to check staged changes: "
                f"{result.error or 'unknown error'}",
                metadata={
                    "path": path,
                },
            )

        # returncode == 1 signifie :
        # des changements sont bien présents.
        return ToolResult(
            success=True,
            output=None,
            error=None,
            metadata={
                "path": path,
                "staged": True,
            },
        )

    # ------------------------------------------------------------------
    # COMMIT
    # ------------------------------------------------------------------

    async def _create_commit(
        self,
        registry: Any,
        cwd: Path,
        message: str,
        path: str,
    ) -> ToolResult:
        """Crée le commit Git."""

        command = self._build_commit_command(message)

        result = await self._run_git(
            registry=registry,
            command=command,
            cwd=cwd,
        )

        if result.success:
            return result

        return self._error(
            "git commit failed: "
            f"{result.error or 'unknown error'}",
            metadata={
                "path": path,
                "commit_output": result.output,
            },
        )

    # ------------------------------------------------------------------
    # HASH
    # ------------------------------------------------------------------

    async def _get_commit_hash(
        self,
        registry: Any,
        cwd: Path,
    ) -> str | None:
        """Retourne le hash du commit courant."""

        result = await self._run_git(
            registry=registry,
            command="git rev-parse HEAD",
            cwd=cwd,
        )

        if not result.success:
            return None

        output = result.output

        if not isinstance(output, str):
            return None

        commit_hash = output.strip()

        return commit_hash or None

    # ------------------------------------------------------------------
    # GIT EXECUTION
    # ------------------------------------------------------------------

    @staticmethod
    async def _run_git(
        registry: Any,
        command: str,
        cwd: Path,
    ) -> ToolResult:
        """Exécute une commande Git via run_command."""

        try:
            run_command = registry.get("run_command")

        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    "GitCommitTool: unable to get "
                    f"run_command: {exc}"
                ),
            )

        if run_command is None:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    "GitCommitTool: run_command tool "
                    "not found"
                ),
            )

        try:
            result = await run_command.run(
                command=command,
                timeout=30,
                cwd=str(cwd),
            )

        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    "GitCommitTool: run_command failed: "
                    f"{exc}"
                ),
            )

        if isinstance(result, ToolResult):
            return result

        return ToolResult(
            success=False,
            output=None,
            error=(
                "GitCommitTool: run_command returned "
                "an invalid result"
            ),
        )

    # ------------------------------------------------------------------
    # COMMAND
    # ------------------------------------------------------------------

    @staticmethod
    def _build_commit_command(message: str) -> str:
        """
        Construit une commande compatible avec shlex.split().

        Le message devient un seul argument pour git -m.
        """

        escaped = (
            message
            .replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
        )

        return f'git commit -m "{escaped}"'

    # ------------------------------------------------------------------
    # SUCCESS
    # ------------------------------------------------------------------

    @staticmethod
    def _success_result(
        message: str,
        path: str,
        cwd: Path,
        commit_hash: str | None,
    ) -> ToolResult:
        """Construit le résultat final d'un commit réussi."""

        return ToolResult(
            success=True,
            output={
                "hash": commit_hash,
                "message": message,
            },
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
