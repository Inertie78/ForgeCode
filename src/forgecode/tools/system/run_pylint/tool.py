# tools/system/run_pylint/tool.py

"""Tool RunPylintTool — façade d'orchestration."""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult

from .args import RunPylintArgs
from .execution import execute_pylint
from .output import prepare_output
from .result import build_result, error_result


class RunPylintTool(Tool):
    name = "run_pylint"

    description = (
        "Lance pylint sur un fichier ou un dossier de la sandbox "
        "et renvoie un score (0-10) et la liste structurée des "
        "messages. success=True si score >= fail_under."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Lance pylint dans la sandbox."""
        try:
            args = RunPylintArgs(**kwargs)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(f"Invalid arguments: {exc}")

        sandbox = self.get_sandbox()
        if sandbox is None:
            return error_result(
                "RunPylintTool: sandbox is not initialized"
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

        process_result = await execute_pylint(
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
            fail_under=args.fail_under,
        )


__all__ = ["RunPylintTool"]
