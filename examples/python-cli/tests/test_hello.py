# examples/python-cli/tests/test_hello.py

"""Tests de hello.py."""

from __future__ import annotations

from src.hello import greet, main


def test_greet_default() -> None:
    """greet() sans argument retourne le message par défaut."""
    assert greet() == "Hello, ForgeCode!"


def test_greet_with_name() -> None:
    """greet(name) personnalise le message."""
    assert greet("Alice") == "Hello, Alice!"


def test_main_default(capsys) -> None:
    """main() sans argument affiche le message par défaut."""
    exit_code = main([])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == "Hello, ForgeCode!"


def test_main_with_arg(capsys) -> None:
    """main(['Bob']) affiche le message personnalisé."""
    exit_code = main(["Bob"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == "Hello, Bob!"
