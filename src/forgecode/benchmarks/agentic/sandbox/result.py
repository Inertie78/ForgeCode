# benchmarks/agentic/sandbox/result.py

"""SandboxResult : résultat d'une exécution en sandbox."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class SandboxResult:
    """Résultat d'une exécution en sandbox."""

    passed: bool
    exit_code: int
    stdout: str
    stderr: str
    duration_s: float
    timed_out: bool = False
    error: Optional[str] = None
    markdown_stripped: bool = False
    external_passed: Optional[bool] = None
    external_score: Optional[float] = None
    external_output: str = ""
    external_error: Optional[str] = None
    power_wh: Optional[float] = None
    power_details: Optional[dict] = None

    def to_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_s": round(self.duration_s, 3),
            "timed_out": self.timed_out,
            "error": self.error,
            "markdown_stripped": self.markdown_stripped,
            "external_passed": self.external_passed,
            "external_score": self.external_score,
            "external_output": self.external_output,
            "external_error": self.external_error,
            "power_wh": self.power_wh,
            "power_details": self.power_details,
        }
