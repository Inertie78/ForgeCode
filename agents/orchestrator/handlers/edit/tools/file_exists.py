# agents/orchestrator/handlers/edit/tools/file_exists.py

"""
Handler pour file_exists.

Note : ce handler a un contrat spécial :
    - success=True + exists=True : fichier existe
    - success=True + exists=False : fichier n'existe pas (pas une erreur)
    - success=False : erreur d'exécution
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    PATH_KEY,
    TIMELINE_FILE_EXISTS_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class FileExistsHandler(BaseEditTool):
    """Handler pour file_exists."""

    @property
    def tool_name(self) -> str:
        return "file_exists"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        path = step.get(PATH_KEY, "")

        if not path:
            return ValidationError(
                f"Missing 'path' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"path": step.get(PATH_KEY, "")}

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_FILE_EXISTS_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        path = step.get(PATH_KEY, "")
        exists = self._extract_exists(result)

        return json.dumps(
            {
                "success": True,
                "exists": exists,
                "path": path,
            },
            ensure_ascii=False,
        )

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        path = step.get(PATH_KEY, "")

        return json.dumps(
            {
                "success": True,
                "exists": bool(result),
                "path": path,
            },
            ensure_ascii=False,
        )

    def build_failure(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """
        Important : si le tool retourne success=False,
        on considère que le fichier N'EXISTE PAS.

        C'est le comportement historique du handler.
        """
        path = step.get(PATH_KEY, "")

        return json.dumps(
            {
                "success": True,
                "exists": False,
                "path": path,
            },
            ensure_ascii=False,
        )

    @staticmethod
    def _extract_exists(result: Any) -> bool:
        """Extrait la valeur 'exists' du résultat."""
        output = getattr(result, "output", None)

        if output is None:
            return True  # success=True → existe

        return bool(output)
