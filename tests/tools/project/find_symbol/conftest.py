# tests/tools/project/find_symbol/conftest.py

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    """
    Crée un projet de test avec plusieurs fichiers Python et JS.

    Structure :
        tmp/
        ├── main.py              (fonctions + classe + variable)
        ├── utils.py             (fonctions + méthode)
        ├── sub/
        │   └── helper.py        (fonction greet)
        ├── app.js               (fonctions + variable JS)
        ├── __pycache__/
        │   └── cached.py        (doit être ignoré)
        ├── .git/
        │   └── config.py        (doit être ignoré)
        ├── node_modules/
        │   └── lib.py           (doit être ignoré)
        └── README.md            (extension non supportée)
    """
    # main.py
    (tmp_path / "main.py").write_text(
        "def greet(name):\n"
        "    return 'Hello, ' + name\n"
        "\n"
        "class Greeter:\n"
        "    def __init__(self):\n"
        "        pass\n"
        "\n"
        "GREETING = 'hello'\n",
        encoding="utf-8",
    )

    # utils.py
    (tmp_path / "forgecode.utils.py").write_text(
        "def helper():\n"
        "    pass\n"
        "\n"
        "def compute():\n"
        "    return 42\n",
        encoding="utf-8",
    )

    # sub/helper.py
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "helper.py").write_text(
        "def greet():\n"
        "    return 'hi'\n",
        encoding="utf-8",
    )

    # app.js
    (tmp_path / "app.js").write_text(
        "function greet() {\n"
        "    return 'hello';\n"
        "}\n"
        "\n"
        "const answer = 42;\n",
        encoding="utf-8",
    )

    # Dossiers ignorés
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "cached.py").write_text(
        "def greet():\n    pass\n",
        encoding="utf-8",
    )

    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "config.py").write_text(
        "def greet():\n    pass\n",
        encoding="utf-8",
    )

    node_dir = tmp_path / "node_modules"
    node_dir.mkdir()
    (node_dir / "lib.py").write_text(
        "def greet():\n    pass\n",
        encoding="utf-8",
    )

    # Fichier non supporté
    (tmp_path / "README.md").write_text(
        "def greet():\n    pass\n",
        encoding="utf-8",
    )

    return tmp_path


@pytest.fixture
def simple_python_file(tmp_path: Path) -> Path:
    """Fichier Python simple avec un symbole unique."""
    f = tmp_path / "simple.py"
    f.write_text(
        "def greet(name):\n"
        "    return name\n",
        encoding="utf-8",
    )
    return f


@pytest.fixture
def empty_file(tmp_path: Path) -> Path:
    """Fichier vide."""
    f = tmp_path / "empty.py"
    f.write_text("", encoding="utf-8")
    return f


@pytest.fixture
def unreadable_file(tmp_path: Path) -> Path:
    """Fichier binaire non décodable en UTF-8."""
    f = tmp_path / "binary.py"
    f.write_bytes(b"\xff\xfe\x00\x01\x02\x03")
    return f
