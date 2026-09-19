# tools/project/analyze_dependencies.py

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

from core.logger import LoggerManager
from tools.base_tool import Tool, ToolResult

logger = LoggerManager.get_logger(__name__)


class AnalyzeDependenciesTool(Tool):
    name = "analyze_dependencies"
    description = (
        "Analyze project dependencies from requirements.txt, "
        "package.json, Cargo.toml, etc."
    )

    # Table de dispatch : filename -> parser
    _PARSERS: dict[str, str] = {
        "requirements.txt": "_parse_requirements",
        "package.json": "_parse_package_json",
        "Cargo.toml": "_parse_cargo_toml",
        "pyproject.toml": "_parse_pyproject_toml",
        "poetry.lock": "_parse_poetry_lock",
        "yarn.lock": "_parse_yarn_lock",
        "package-lock.json": "_parse_package_lock",
    }

    async def run(self, **kwargs: Any) -> ToolResult:
        root = kwargs.get("root", "workspace")
        try:
            dependencies = await self._analyze(root)
            return ToolResult(
                success=True,
                output=dependencies,
                metadata={
                    "root": root,
                    "files_found": len(dependencies.get("files", [])),
                },
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to analyze dependencies: {exc}",
            )

    async def _analyze(self, root: str) -> dict[str, Any]:
        root_path = Path(root).resolve()
        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        result: dict[str, Any] = {
            "files": [],
            "dependencies": {},
            "dev_dependencies": {},
            "summary": {},
        }

        for filename, method_name in self._PARSERS.items():
            file_path = root_path / filename
            if not file_path.exists():
                continue

            parser = getattr(self, method_name)
            try:
                deps = await parser(file_path)
            except Exception as exc:
                logger.warning(
                    "⚠️ [AnalyzeDependencies] %s parse failed: %s",
                    filename, exc,
                )
                continue

            if not deps:
                continue

            result["files"].append(filename)
            result["dependencies"].update(deps.get("dependencies", {}))
            result["dev_dependencies"].update(deps.get("dev_dependencies", {}))

        result["summary"] = {
            "total_dependencies": len(result["dependencies"]),
            "total_dev_dependencies": len(result["dev_dependencies"]),
            "total_files": len(result["files"]),
        }
        return result

    # ------------------------------------------------------------------
    # Helpers de parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _dep_entry(
        version: str,
        source: Path,
        operator: str | None = None,
    ) -> dict[str, Any]:
        entry: dict[str, Any] = {"version": version, "source": str(source)}
        if operator:
            entry["operator"] = operator
        return entry

    @staticmethod
    def _load_toml(path: Path) -> dict[str, Any]:
        with open(path, "rb") as f:
            return tomllib.load(f)

    # ------------------------------------------------------------------
    # Parsers
    # ------------------------------------------------------------------

    async def _parse_requirements(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        pattern = re.compile(r"^([a-zA-Z0-9_\-]+)([=<>~!]+)(.+)$")

        with open(file_path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                match = pattern.match(line)
                if match:
                    name, operator, version = match.groups()
                    result["dependencies"][name] = self._dep_entry(
                        version, file_path, operator
                    )
        return result

    async def _parse_package_json(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        data = json.loads(file_path.read_text(encoding="utf-8"))

        for name, version in data.get("dependencies", {}).items():
            result["dependencies"][name] = self._dep_entry(version, file_path)

        for name, version in data.get("devDependencies", {}).items():
            result["dev_dependencies"][name] = self._dep_entry(version, file_path)

        return result

    async def _parse_cargo_toml(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        data = self._load_toml(file_path)

        for name, version in data.get("dependencies", {}).items():
            if isinstance(version, dict):
                version = version.get("version", "*")
            result["dependencies"][name] = self._dep_entry(version, file_path)

        return result

    async def _parse_pyproject_toml(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        data = self._load_toml(file_path)

        # Poetry
        poetry = data.get("tool", {}).get("poetry", {})
        for name, version in poetry.get("dependencies", {}).items():
            if name == "python":
                continue
            if not isinstance(version, str):
                version = version.get("version", "*")
            result["dependencies"][name] = self._dep_entry(version, file_path)

        # PEP 621
        pattern = re.compile(r"^([a-zA-Z0-9_\-]+)([=<>~!]+)(.+)$")
        for dep in data.get("project", {}).get("dependencies", []):
            match = pattern.match(dep)
            if match:
                name, operator, version = match.groups()
                result["dependencies"][name] = self._dep_entry(
                    version, file_path, operator
                )

        return result

    async def _parse_poetry_lock(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        data = self._load_toml(file_path)

        for pkg in data.get("package", []):
            name = pkg.get("name", "")
            version = pkg.get("version", "")
            if name and version:
                result["dependencies"][name] = self._dep_entry(version, file_path)

        return result

    async def _parse_yarn_lock(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        content = file_path.read_text(encoding="utf-8")
        pattern = re.compile(
            r'^([^@\n]+)@[^:]+:\s*\n\s+version "([^"]+)"',
            re.MULTILINE,
        )

        for match in pattern.finditer(content):
            name, version = match.groups()
            result["dependencies"][name] = self._dep_entry(version, file_path)

        return result

    async def _parse_package_lock(self, file_path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {"dependencies": {}, "dev_dependencies": {}}
        data = json.loads(file_path.read_text(encoding="utf-8"))

        for name, info in data.get("packages", {}).items():
            if name == "":
                continue
            version = info.get("version", "")
            if version:
                result["dependencies"][name] = self._dep_entry(version, file_path)

        return result
