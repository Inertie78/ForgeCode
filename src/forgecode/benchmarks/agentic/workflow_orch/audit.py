# benchmarks/agentic/workflow_orch/audit.py

"""Contexte d'audit d'un run orchestrateur."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class OrchRunContext:
    """Contexte d'un run orchestrateur (utilisé pour audit)."""

    workspace: Path
    prompt: str
    result: Any = None
    meta: dict[str, Any] = field(default_factory=dict)
    elapsed_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "workspace": str(self.workspace),
            "prompt": self.prompt,
            "elapsed_s": round(self.elapsed_s, 3),
            "meta": {
                k: v for k, v in self.meta.items()
                if k in ("timeline", "errors_detected", "retry_count")
            },
        }
