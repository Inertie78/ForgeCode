# tests/commands/test_command.py

"""Tests de ``Command`` : validation et immuabilité."""

from __future__ import annotations

import pytest

from forgecode.commands import Command


def _noop(ctx, args):  # noqa: ARG001
    return None


def _mk(**overrides) -> Command:
    base = {
        "name": "doctor",
        "summary": "Diagnostique l'environnement",
        "transports": frozenset({"cli", "tui"}),
        "handler": _noop,
    }
    base.update(overrides)
    return Command(**base)


def test_command_minimal_valid() -> None:
    cmd = _mk()
    assert cmd.name == "doctor"
    assert cmd.transports == frozenset({"cli", "tui"})
    assert cmd.aliases == frozenset()
    assert cmd.help == ""


def test_command_qualified_name_valid() -> None:
    cmd = _mk(name="memory.long-term")
    assert cmd.name == "memory.long-term"


def test_command_empty_name_rejected() -> None:
    with pytest.raises(ValueError, match="vide"):
        _mk(name="")


def test_command_slash_prefix_rejected() -> None:
    with pytest.raises(ValueError, match="préfixer"):
        _mk(name="/doctor")


def test_command_space_in_name_rejected() -> None:
    with pytest.raises(ValueError, match="pas d'espace"):
        _mk(name="doc tor")


def test_command_empty_transports_rejected() -> None:
    with pytest.raises(ValueError, match="au moins un transport"):
        _mk(transports=frozenset())


def test_command_unknown_transport_rejected() -> None:
    with pytest.raises(ValueError, match="transport inconnu"):
        _mk(transports=frozenset({"grpc"}))


def test_command_empty_summary_rejected() -> None:
    with pytest.raises(ValueError, match="summary requis"):
        _mk(summary="")


def test_command_long_summary_rejected() -> None:
    with pytest.raises(ValueError, match="summary > 80"):
        _mk(summary="x" * 81)


def test_command_summary_at_limit_valid() -> None:
    cmd = _mk(summary="x" * 80)
    assert len(cmd.summary) == 80


def test_command_self_alias_rejected() -> None:
    with pytest.raises(ValueError, match="alias identique au nom"):
        _mk(name="quit", aliases=frozenset({"quit"}))


def test_command_empty_alias_rejected() -> None:
    with pytest.raises(ValueError, match="alias vide"):
        _mk(aliases=frozenset({""}))


def test_command_slash_alias_rejected() -> None:
    with pytest.raises(ValueError, match="ne doit pas commencer par"):
        _mk(aliases=frozenset({"/exit"}))


def test_command_is_frozen() -> None:
    cmd = _mk()
    with pytest.raises(Exception):  # FrozenInstanceError (dataclass)
        cmd.name = "other"  # type: ignore[misc]
