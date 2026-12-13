# tests/chat/tui/test_suggestions.py

"""Tests de ``suggest_from_context`` (P2.2)."""

from __future__ import annotations

from forgecode.chat.tui.context import ContextSnapshot
from forgecode.chat.tui.suggestions import suggest_from_context


def test_suggest_fallback_empty_context() -> None:
    """Contexte vide → suggestions statiques."""
    ctx = ContextSnapshot()
    suggestions = suggest_from_context(ctx)
    assert len(suggestions) == 2
    assert suggestions[0][0] == "/files"
    assert suggestions[1][0] == "/model current"


def test_suggest_tests_failed_priority() -> None:
    """Tests en échec → priorité maximale."""
    ctx = ContextSnapshot(tests_failed=3)
    suggestions = suggest_from_context(ctx)
    assert suggestions[0][0].startswith('/run "corriger')
    assert "3 test(s)" in suggestions[0][1]


def test_suggest_git_modified() -> None:
    """Fichiers git modifiés → suggestion."""
    ctx = ContextSnapshot(git_modified=5)
    suggestions = suggest_from_context(ctx)
    assert any("committer" in s[0] for s in suggestions)


def test_suggest_python_code() -> None:
    """Code Python → suggestion refactor."""
    ctx = ContextSnapshot(workspace_languages={"python": 12})
    suggestions = suggest_from_context(ctx)
    assert any("refactorer" in s[0] for s in suggestions)


def test_suggest_memory_records() -> None:
    """Records mémoire → suggestion /memory procedural."""
    ctx = ContextSnapshot(memory_records=8)
    suggestions = suggest_from_context(ctx)
    assert any("memory procedural" in s[0] for s in suggestions)


def test_suggest_max_limit() -> None:
    """Limite max respectée."""
    ctx = ContextSnapshot(
        tests_failed=3,
        git_modified=5,
        workspace_languages={"python": 12},
        memory_records=8,
    )
    suggestions = suggest_from_context(ctx, max_suggestions=2)
    assert len(suggestions) == 2
    # Priorité respectée : tests en échec d'abord
    assert "tests" in suggestions[0][0]


def test_suggest_priority_order() -> None:
    """Ordre des priorités : tests > git > python > memory."""
    ctx = ContextSnapshot(
        tests_failed=1,
        git_modified=2,
        workspace_languages={"python": 3},
        memory_records=4,
    )
    suggestions = suggest_from_context(ctx)
    assert len(suggestions) == 4
    assert "tests" in suggestions[0][0]
    assert "committer" in suggestions[1][0]
    assert "refactorer" in suggestions[2][0]
    assert "memory procedural" in suggestions[3][0]


def test_suggest_mixed_git_and_python() -> None:
    """Git + Python, pas de tests → ordre git > python."""
    ctx = ContextSnapshot(
        git_modified=2,
        workspace_languages={"python": 3},
    )
    suggestions = suggest_from_context(ctx)
    assert "committer" in suggestions[0][0]
    assert "refactorer" in suggestions[1][0]


def test_suggest_only_memory() -> None:
    """Seulement mémoire → pas de fallback."""
    ctx = ContextSnapshot(memory_records=10)
    suggestions = suggest_from_context(ctx)
    assert len(suggestions) == 1
    assert "memory" in suggestions[0][0]


def test_suggest_returns_tuples() -> None:
    """Chaque suggestion est un tuple (cmd, desc)."""
    ctx = ContextSnapshot(tests_failed=1)
    suggestions = suggest_from_context(ctx)
    for cmd, desc in suggestions:
        assert isinstance(cmd, str)
        assert isinstance(desc, str)
