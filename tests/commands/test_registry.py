# tests/commands/test_registry.py

"""Tests de ``CommandRegistry`` : enregistrement, alias, listing."""

from __future__ import annotations

import pytest

from forgecode.commands import Command, CommandRegistry


def _noop(ctx, args):  # noqa: ARG001
    return None


def _mk(
    name: str,
    *,
    aliases: frozenset[str] = frozenset(),
    transports: frozenset[str] = frozenset({"cli"}),
) -> Command:
    return Command(
        name=name,
        summary=f"cmd {name}",
        transports=transports,  # type: ignore[arg-type]
        handler=_noop,
        aliases=aliases,
    )


def test_register_and_get() -> None:
    reg = CommandRegistry()
    reg.register(_mk("doctor"))
    cmd = reg.get("doctor")
    assert cmd is not None
    assert cmd.name == "doctor"


def test_get_unknown_returns_none() -> None:
    reg = CommandRegistry()
    assert reg.get("nope") is None


def test_alias_resolution() -> None:
    reg = CommandRegistry()
    reg.register(_mk("quit", aliases=frozenset({"exit", "q"})))
    for name in ("quit", "exit", "q"):
        cmd = reg.get(name)
        assert cmd is not None
        assert cmd.name == "quit"


def test_duplicate_name_rejected() -> None:
    reg = CommandRegistry()
    reg.register(_mk("doctor"))
    with pytest.raises(ValueError, match="déjà enregistrée"):
        reg.register(_mk("doctor"))


def test_alias_collision_with_name_rejected() -> None:
    reg = CommandRegistry()
    reg.register(_mk("doctor"))
    with pytest.raises(ValueError, match="collisionne"):
        reg.register(_mk("docteur", aliases=frozenset({"doctor"})))


def test_alias_collision_with_alias_rejected() -> None:
    reg = CommandRegistry()
    reg.register(_mk("quit", aliases=frozenset({"exit"})))
    with pytest.raises(ValueError, match="déjà pris"):
        reg.register(_mk("leave", aliases=frozenset({"exit"})))


def test_name_collision_with_alias_rejected() -> None:
    reg = CommandRegistry()
    reg.register(_mk("quit", aliases=frozenset({"exit"})))
    with pytest.raises(ValueError, match="déjà utilisé comme alias"):
        reg.register(_mk("exit"))


def test_list_filters_by_transport() -> None:
    reg = CommandRegistry()
    reg.register(_mk("a", transports=frozenset({"cli"})))
    reg.register(_mk("b", transports=frozenset({"tui"})))
    reg.register(_mk("c", transports=frozenset({"cli", "tui"})))
    assert [c.name for c in reg.list("cli")] == ["a", "c"]
    assert [c.name for c in reg.list("tui")] == ["b", "c"]


def test_list_sorted_by_name() -> None:
    reg = CommandRegistry()
    for name in ("zebra", "alpha", "mike"):
        reg.register(_mk(name))
    assert [c.name for c in reg.list("cli")] == ["alpha", "mike", "zebra"]


def test_all_returns_registration_order() -> None:
    reg = CommandRegistry()
    reg.register(_mk("first"))
    reg.register(_mk("second"))
    assert [c.name for c in reg.all()] == ["first", "second"]


def test_contains_and_len() -> None:
    reg = CommandRegistry()
    reg.register(_mk("doctor", aliases=frozenset({"doc"})))
    assert "doctor" in reg
    assert "doc" in reg
    assert "nope" not in reg
    assert len(reg) == 1
