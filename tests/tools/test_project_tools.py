# tests/tools/test_project_tools.py

import pytest
from pathlib import Path

from forgecode.tools.project.summarize_project import SummarizeProjectTool
from forgecode.tools.project.analyze_dependencies import AnalyzeDependenciesTool
from forgecode.tools.project.generate_architecture import GenerateArchitectureTool
from forgecode.tools.project.find_symbol import FindSymbolTool


@pytest.mark.asyncio
async def test_summarize_project(tmp_path):
    """Test du résumé de projet."""

    # Créer une structure de projet de test
    (tmp_path / "test.py").write_text("print('Hello')\nprint('World')")
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "util.py").write_text("def helper(): pass")

    tool = SummarizeProjectTool()
    result = await tool.run(root=str(tmp_path), max_files=10)

    assert result.success
    assert result.output is not None
    assert "files" in result.output
    assert len(result.output["files"]) == 2


@pytest.mark.asyncio
async def test_analyze_dependencies(tmp_path):
    """Test de l'analyse des dépendances."""

    # Créer un requirements.txt de test
    (tmp_path / "requirements.txt").write_text(
        "requests==2.28.1\npytest>=7.0.0\nflask<3.0.0"
    )

    tool = AnalyzeDependenciesTool()
    result = await tool.run(root=str(tmp_path))

    assert result.success
    assert result.output is not None
    assert "dependencies" in result.output
    assert len(result.output["dependencies"]) == 3


@pytest.mark.asyncio
async def test_find_symbol(tmp_path):
    """Test de la recherche de symboles."""

    # Créer un fichier Python de test
    (tmp_path / "test.py").write_text(
        "def greet(name):\n"
        "    return 'Hello, ' + name\n"
        "\n"
        "class Greeter:\n"
        "    def __init__(self):\n"
        "        pass"
    )

    tool = FindSymbolTool()
    result = await tool.run(symbol="greet", root=str(tmp_path))

    assert result.success
    assert result.output is not None
    assert len(result.output) > 0
    assert result.output[0]["name"] == "greet"


@pytest.mark.asyncio
async def test_generate_architecture(tmp_path):
    """Test de la génération d'architecture."""

    # Créer une structure de projet de test
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("def main(): pass")
    (tmp_path / "src" / "forgecode.utils.py").write_text("def util(): pass")

    tool = GenerateArchitectureTool()
    result = await tool.run(root=str(tmp_path), max_depth=3)

    assert result.success
    assert result.output is not None
    assert "structure" in result.output

class TestSummarizeProjectHelpers:
    """Tests unitaires des helpers extraits (refactoring C → A)."""

    def _tool(self):
        return SummarizeProjectTool()

    def test_should_skip_dir(self):
        tool = self._tool()
        assert tool._should_skip_dir(Path("/x/.git")) is True
        assert tool._should_skip_dir(Path("/x/__pycache__")) is True
        assert tool._should_skip_dir(Path("/x/src")) is False

    def test_should_skip_file(self):
        tool = self._tool()
        assert tool._should_skip_file(Path("/x/a.pyc")) is True
        assert tool._should_skip_file(Path("/x/.DS_Store")) is True
        assert tool._should_skip_file(Path("/x/a.py")) is False

    def test_read_file_info_ok(self, tmp_path):
        tool = self._tool()
        f = tmp_path / "a.py"
        f.write_text("l1\nl2\nl3\n")
        lines, content = tool._read_file_info(f, include_content=True)
        assert lines == 3
        assert content == "l1\nl2\nl3\n"  # attention: "\n".join(lines)

    def test_read_file_info_missing_file(self, tmp_path):
        tool = self._tool()
        lines, content = tool._read_file_info(tmp_path / "nope.py", False)
        assert lines == 0
        assert content is None

    def test_empty_summary(self, tmp_path):
        tool = self._tool()
        summary = tool._empty_summary(tmp_path)
        assert summary["name"] == tmp_path.name
        assert summary["total_files"] == 0
        assert summary["files"] == []

    def test_accumulate(self):
        tool = self._tool()
        summary = tool._empty_summary(Path("/x"))
        entry = {"lines": 10, "type": "Python"}
        tool._accumulate(summary, entry)
        tool._accumulate(summary, entry)
        assert summary["total_files"] == 2
        assert summary["total_lines"] == 20
        assert summary["file_types"]["Python"] == 2

    def test_read_file_info_preserves_content_exactly(self, tmp_path):
        """Régression : "\n".join(readlines()) doublait les sauts de ligne."""
        tool = self._tool()
        f = tmp_path / "a.py"
        original = "line1\nline2\nline3\n"
        f.write_text(original)
        _, content = tool._read_file_info(f, include_content=True)
        assert content == original
