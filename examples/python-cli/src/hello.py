# examples/python-cli/src/hello.py

"""Petit CLI Python qui dit bonjour."""

from __future__ import annotations

import sys


def greet(name: str = "ForgeCode") -> str:
    """Retourne un message de salutation."""
    return f"Hello, {name}!"


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée CLI."""
    args = argv if argv is not None else sys.argv[1:]
    name = args[0] if args else "ForgeCode"
    print(greet(name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
