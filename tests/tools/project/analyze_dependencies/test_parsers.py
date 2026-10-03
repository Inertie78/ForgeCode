# tests/tools/project/analyze_dependencies/test_parsers.py

"""Tests unitaires des parsers de dépendances."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.tools.project.analyze_dependencies.parsers.cargo_toml import CargoTomlParser
from forgecode.tools.project.analyze_dependencies.parsers.package_json import PackageJsonParser
from forgecode.tools.project.analyze_dependencies.parsers.poetry_lock import PoetryLockParser
from forgecode.tools.project.analyze_dependencies.parsers.pyproject_toml import PyprojectTomlParser
from forgecode.tools.project.analyze_dependencies.parsers.requirements import RequirementsParser
from forgecode.tools.project.analyze_dependencies.parsers.yarn_lock import YarnLockParser


# ============================================================================
# Requirements
# ============================================================================

class TestRequirementsParser:
    async def test_basic(self, tmp_path: Path):
        req = tmp_path / "requirements.txt"
        req.write_text("requests==2.31.0\npydantic>=2.0\n")

        result = await RequirementsParser().parse(req)

        assert "requests" in result.dependencies
        assert result.dependencies["requests"]["version"] == "2.31.0"
        assert result.dependencies["requests"]["operator"] == "=="

    async def test_comments_ignored(self, tmp_path: Path):
        req = tmp_path / "requirements.txt"
        req.write_text("# comment\nrequests==2.31.0\n")

        result = await RequirementsParser().parse(req)

        assert len(result.dependencies) == 1
        assert "requests" in result.dependencies

    async def test_empty_file(self, tmp_path: Path):
        req = tmp_path / "requirements.txt"
        req.write_text("")

        result = await RequirementsParser().parse(req)

        assert result.is_empty()


# ============================================================================
# package.json
# ============================================================================

class TestPackageJsonParser:
    async def test_basic(self, tmp_path: Path):
        pkg = tmp_path / "package.json"
        pkg.write_text(json.dumps({
            "dependencies": {"react": "^18.0.0"},
            "devDependencies": {"jest": "^29.0.0"},
        }))

        result = await PackageJsonParser().parse(pkg)

        assert result.dependencies["react"]["version"] == "^18.0.0"
        assert result.dev_dependencies["jest"]["version"] == "^29.0.0"


# ============================================================================
# Cargo.toml
# ============================================================================

class TestCargoTomlParser:
    async def test_basic(self, tmp_path: Path):
        cargo = tmp_path / "Cargo.toml"
        cargo.write_text(
            '[dependencies]\nserde = "1.0"\ntokio = { version = "1.0", features = ["full"] }\n'
        )

        result = await CargoTomlParser().parse(cargo)

        assert result.dependencies["serde"]["version"] == "1.0"
        assert result.dependencies["tokio"]["version"] == "1.0"


# ============================================================================
# pyproject.toml
# ============================================================================

class TestPyprojectTomlParser:
    async def test_pep621(self, tmp_path: Path):
        pyproj = tmp_path / "pyproject.toml"
        pyproj.write_text(
            '[project]\nname = "test"\ndependencies = ["requests==2.31.0"]\n'
        )

        result = await PyprojectTomlParser().parse(pyproj)

        assert "requests" in result.dependencies

    async def test_poetry(self, tmp_path: Path):
        pyproj = tmp_path / "pyproject.toml"
        pyproj.write_text(
            '[tool.poetry.dependencies]\npython = "^3.11"\nrequests = "^2.31.0"\n'
        )

        result = await PyprojectTomlParser().parse(pyproj)

        assert "requests" in result.dependencies
        assert "python" not in result.dependencies  # skip python version


# ============================================================================
# poetry.lock
# ============================================================================

class TestPoetryLockParser:
    async def test_basic(self, tmp_path: Path):
        lock = tmp_path / "poetry.lock"
        lock.write_text(
            '[[package]]\nname = "requests"\nversion = "2.31.0"\n'
        )

        result = await PoetryLockParser().parse(lock)

        assert result.dependencies["requests"]["version"] == "2.31.0"


# ============================================================================
# yarn.lock
# ============================================================================

class TestYarnLockParser:
    async def test_basic(self, tmp_path: Path):
        lock = tmp_path / "yarn.lock"
        lock.write_text(
            'react@^18.0.0:\n  version "18.2.0"\n'
        )

        result = await YarnLockParser().parse(lock)

        assert "react" in result.dependencies
        assert result.dependencies["react"]["version"] == "18.2.0"
