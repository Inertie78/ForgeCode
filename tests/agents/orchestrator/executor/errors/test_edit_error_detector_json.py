# tests/agents/orchestrator/executor/errors/test_edit_error_detector_json.py

"""Tests de détection d'échec d'édition avec JSON encodé."""

from __future__ import annotations

from forgecode.agents.orchestrator.executor.errors.edit_error_detector import (
    edit_has_failed,
)


class TestEditHasFailedJsonStrings:
    """Vérifie que les strings JSON-encodées sont correctement détectées."""

    def test_string_with_json_quotes(self):
        """Une string JSON-encodée (guillemets) est détectée."""
        assert edit_has_failed('"ERROR: No patch generated"') is True

    def test_string_without_json_quotes(self):
        """Une string brute est détectée."""
        assert edit_has_failed("ERROR: No patch generated") is True

    def test_json_dict_string(self):
        """Une string encodant un dict d'erreur est détectée."""
        assert (
            edit_has_failed('{"success": false, "error": "..."}')
            is True
        )

    def test_empty_string(self):
        """Une string vide n'est pas une erreur."""
        assert edit_has_failed("") is False

    def test_json_quoted_success_string(self):
        """Une string de succès JSON-encodée n'est pas une erreur."""
        assert edit_has_failed('"Done."') is False
