# tools/system/run_xenon/tool.py

"""Tool RunXenonTool — façade d'orchestration."""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult

from .args import RunXenonArgs
from .execution import execute_radon
from .output import prepare_output
from .result import build_result, error_result


class RunXenonTool(Tool):
    name = "run_xenon"

    description = (
        "Mesure la complexité cyclomatique (radon cc) d'un fichier "
        "ou dossier de la sandbox. success=True si aucun bloc ne "
        "dépasse max_absolute. Expose max_rank, blocks_above_b et "
        "la liste complète des blocs."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Lance radon cc dans la sandbox."""
        try:
            args = RunXenonArgs(**kwargs)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(f"Invalid arguments: {exc}")

        sandbox = self.get_sandbox()
        if sandbox is None:
            return error_result(
                "RunXenonTool: sandbox is not initialized"
            )

        # Résolution sécurisée du chemin cible
        try:
            target = sandbox.resolve(args.path)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(
                f"Invalid path '{args.path}': {exc}",
                metadata={"path": args.path},
            )

        if not target.exists():
            return error_result(
                f"Path does not exist: {args.path}",
                metadata={"path": args.path, "resolved": str(target)},
            )

        process_result = await execute_radon(
            target=target,
            cwd=sandbox.root,
            timeout=args.timeout,
        )

        if isinstance(process_result, ToolResult):
            return process_result

        stdout, stderr, returncode = process_result

        stdout, stderr, truncated = prepare_output(
            stdout=stdout,
            stderr=stderr,
            max_output=args.max_output,
        )

        return build_result(
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
            truncated=truncated,
            timeout=args.timeout,
            cwd=sandbox.root,
            path=args.path,
            max_absolute=args.max_absolute,
            max_modules=args.max_modules,
        )


__all__ = ["RunXenonTool"]
