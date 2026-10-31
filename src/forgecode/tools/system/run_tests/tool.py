# tools/system/run_tests/tool.py

"""Tool RunTestsTool — façade d'orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult

from .args import RunTestsArgs
from .execution import build_command, execute_tests
from .output import prepare_output
from .report import read_report
from .result import build_result, error_result
from .sandbox import resolve_test_path


class RunTestsTool(Tool):
    name = "run_tests"

    description = (
        "Lance pytest dans la sandbox et renvoie "
        "un résumé structuré des tests basé sur le rapport JUnit XML. "
        "Accepte un répertoire ou un fichier de tests."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Lance pytest sur le chemin demandé (fichier ou répertoire)."""
        try:
            args = RunTestsArgs(**kwargs)
        except Exception as exc:
            return error_result(f"Invalid arguments: {exc}")

        target_result = resolve_test_path(self, args.path)
        if isinstance(target_result, ToolResult):
            return target_result

        target = target_result

        # If the path is a file, run pytest on the file (cwd = parent).
        # If it's a directory, run pytest on the directory (cwd = dir).
        if target.is_file():
            cwd = target.parent
            pytest_target: Path | None = target
        else:
            cwd = target
            pytest_target = None

        report_path = cwd / ".pytest-report.xml"

        self._remove_old_report(report_path)

        command = build_command(report_path, pytest_target)
        process_result = await execute_tests(
            command=command,
            cwd=cwd,
            timeout=args.timeout,
        )

        if isinstance(process_result, ToolResult):
            return process_result

        stdout, stderr, returncode = process_result

        raw_output, truncated = prepare_output(
            stdout=stdout,
            stderr=stderr,
            max_output=args.max_output,
        )

        summary = read_report(report_path)

        result = build_result(
            returncode=returncode,
            raw_output=raw_output,
            summary=summary,
            truncated=truncated,
            timeout=args.timeout,
            cwd=cwd,
            report_path=report_path,
        )

        self._remove_old_report(report_path)

        return result

    # ------------------------------------------------------------------
    # REPORT CLEANUP
    # ------------------------------------------------------------------

    @staticmethod
    def _remove_old_report(report_path: Path) -> None:
        """Supprime un ancien rapport pytest."""
        try:
            if report_path.exists():
                report_path.unlink()
        except OSError:
            pass


__all__ = ["RunTestsTool"]
