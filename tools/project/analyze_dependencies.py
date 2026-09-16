# tools/project/analyze_dependencies.py

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict

from tools.base_tool import Tool, ToolResult


class AnalyzeDependenciesTool(Tool):
    """
    Tool pour analyser les dépendances du projet.
    """

    name = "analyze_dependencies"
    description = (
        "Analyze project dependencies from requirements.txt, "
        "package.json, Cargo.toml, etc."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Analyse les dépendances du projet.

        Args:
            root: Chemin racine du projet (défaut: workspace)
        """
        root = kwargs.get("root", "workspace")

        try:
            dependencies = await self._analyze(root)

            return ToolResult(
                success=True,
                output=dependencies,
                metadata={"root": root, "files_found": len(dependencies.get("files", []))},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to analyze dependencies: {e}",
            )

    async def _analyze(self, root: str) -> Dict[str, Any]:
        """Analyse les dépendances du projet."""

        root_path = Path(root).resolve()

        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        result = {
            "files": [],
            "dependencies": {},
            "dev_dependencies": {},
            "summary": {},
        }

        # Fichiers de dépendances supportés
        dep_files = {
            "requirements.txt": self._parse_requirements,
            "package.json": self._parse_package_json,
            "Cargo.toml": self._parse_cargo_toml,
            "pyproject.toml": self._parse_pyproject_toml,
            "poetry.lock": self._parse_poetry_lock,
            "yarn.lock": self._parse_yarn_lock,
            "package-lock.json": self._parse_package_lock,
        }

        for filename, parser in dep_files.items():
            file_path = root_path / filename
            if file_path.exists():
                try:
                    deps = await parser(file_path)
                    if deps:
                        result["files"].append(filename)
                        result["dependencies"].update(deps.get("dependencies", {}))
                        result["dev_dependencies"].update(deps.get("dev_dependencies", {}))
                except Exception:
                    pass

        # Résumé
        result["summary"]["total_dependencies"] = len(result["dependencies"])
        result["summary"]["total_dev_dependencies"] = len(result["dev_dependencies"])
        result["summary"]["total_files"] = len(result["files"])

        return result

    async def _parse_requirements(self, file_path: Path) -> Dict[str, Any]:
        """Parse requirements.txt."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Format: package==version ou package>=version
                match = re.match(r"^([a-zA-Z0-9_\-]+)([=<>~!]+)(.+)$", line)
                if match:
                    name, operator, version = match.groups()
                    result["dependencies"][name] = {
                        "version": version,
                        "operator": operator,
                        "source": str(file_path),
                    }

        return result

    async def _parse_package_json(self, file_path: Path) -> Dict[str, Any]:
        """Parse package.json."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for name, version in data.get("dependencies", {}).items():
            result["dependencies"][name] = {
                "version": version,
                "source": str(file_path),
            }

        for name, version in data.get("devDependencies", {}).items():
            result["dev_dependencies"][name] = {
                "version": version,
                "source": str(file_path),
            }

        return result

    async def _parse_cargo_toml(self, file_path: Path) -> Dict[str, Any]:
        """Parse Cargo.toml (TOML simple)."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        import tomllib

        with open(file_path, "rb") as f:
            data = tomllib.load(f)

        for name, version in data.get("dependencies", {}).items():
            if isinstance(version, dict):
                version = version.get("version", "*")
            result["dependencies"][name] = {
                "version": version,
                "source": str(file_path),
            }

        return result

    async def _parse_pyproject_toml(self, file_path: Path) -> Dict[str, Any]:
        """Parse pyproject.toml (poetry, hatch, etc.)."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        import tomllib

        with open(file_path, "rb") as f:
            data = tomllib.load(f)

        # Poetry
        if "tool" in data and "poetry" in data["tool"]:
            poetry = data["tool"]["poetry"]
            for name, version in poetry.get("dependencies", {}).items():
                if name == "python":
                    continue
                result["dependencies"][name] = {
                    "version": version if isinstance(version, str) else version.get("version", "*"),
                    "source": str(file_path),
                }

        # Hatch / PDM
        if "project" in data:
            for dep in data["project"].get("dependencies", []):
                match = re.match(r"^([a-zA-Z0-9_\-]+)([=<>~!]+)(.+)$", dep)
                if match:
                    name, operator, version = match.groups()
                    result["dependencies"][name] = {
                        "version": version,
                        "operator": operator,
                        "source": str(file_path),
                    }

        return result

    async def _parse_poetry_lock(self, file_path: Path) -> Dict[str, Any]:
        """Parse poetry.lock."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        import tomllib

        with open(file_path, "rb") as f:
            data = tomllib.load(f)

        for pkg in data.get("package", []):
            name = pkg.get("name", "")
            version = pkg.get("version", "")
            if name and version:
                result["dependencies"][name] = {
                    "version": version,
                    "source": str(file_path),
                }

        return result

    async def _parse_yarn_lock(self, file_path: Path) -> Dict[str, Any]:
        """Parse yarn.lock (simple)."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Format: package@version: ... version "x.x.x"
        pattern = r'^([^@\n]+)@[^:]+:\s*\n\s+version "([^"]+)"'
        for match in re.finditer(pattern, content, re.MULTILINE):
            name, version = match.groups()
            result["dependencies"][name] = {
                "version": version,
                "source": str(file_path),
            }

        return result

    async def _parse_package_lock(self, file_path: Path) -> Dict[str, Any]:
        """Parse package-lock.json."""

        result = {"dependencies": {}, "dev_dependencies": {}}

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for name, info in data.get("packages", {}).items():
            if name == "":
                continue
            version = info.get("version", "")
            if version:
                result["dependencies"][name] = {
                    "version": version,
                    "source": str(file_path),
                }

        return result
