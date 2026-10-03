# core/context/context_manager.py

from __future__ import annotations

import os
import re
from typing import Any

from forgecode.sandbox.manager import SandboxManager

from .context_builder import ContextBuilder
from .file_reader import ContextFileReader
from .file_scanner import FileScanner
from .file_scorer import FileScorer


class ContextManager:
    """
    ContextManager aligné ForgeCode :

    scan → score → read → build

    Retourne une liste d'objets contextuels :
    {
        "path": str,
        "content": str,
        "score": float,
    }
    """

    _PYTHON_PATH_PATTERN = re.compile(
        r"[\w/.-]+\.py"
    )

    def __init__(
        self,
        workspace_root: str,
        max_tokens: int = 4096,
    ) -> None:
        self.workspace_root = workspace_root
        self.sandbox = SandboxManager(
            root_dir=workspace_root
        )
        self.max_tokens = max_tokens

        self.scanner = FileScanner()
        self.reader = ContextFileReader(sandbox=self.sandbox)
        self.scorer = FileScorer()
        self.builder = ContextBuilder(max_tokens)

    def _scan_files(self) -> list[str]:
        """Scanne le workspace."""

        return self.scanner.scan(
            self.workspace_root
        )

    @staticmethod
    def _extract_paths(query: str) -> list[str]:
        """Extrait les chemins Python présents dans la requête."""

        return ContextManager._PYTHON_PATH_PATTERN.findall(
            query
        )

    @staticmethod
    def _find_explicit_matches(
        files: list[str],
        paths: list[str],
    ) -> list[str]:
        """Trouve les fichiers explicitement mentionnés."""

        if not paths:
            return []

        return [
            path
            for path in files
            if any(
                requested in path
                for requested in paths
            )
        ]

    @staticmethod
    def _find_name_matches(
        files: list[str],
        query: str,
    ) -> list[str]:
        """Trouve les fichiers correspondant au nom recherché."""

        normalized_query = query.lower()

        return [
            path
            for path in files
            if (
                normalized_query in path.lower()
                or os.path.basename(path).lower()
                in normalized_query
            )
        ]

    def _read_matches(
        self,
        paths: list[str],
    ) -> list[dict[str, Any]]:
        """Lit les fichiers sélectionnés."""

        return [
            {
                "path": path,
                "content": self.reader.read(path),
                "score": 1.0,
            }
            for path in paths
        ]

    def _find_direct_matches(
        self,
        files: list[str],
        query: str,
    ) -> list[str]:
        """Applique les stratégies de matching direct."""

        paths = self._extract_paths(query)

        matches = self._find_explicit_matches(
            files,
            paths,
        )

        if matches:
            return matches

        return self._find_name_matches(
            files,
            query,
        )

    def _build_scored_context(
        self,
        files: list[str],
        query: str,
    ) -> list[dict[str, Any]]:
        """Exécute le pipeline scoring → build."""

        scored = self.scorer.score(
            files,
            self.workspace_root,
            query,
        )

        context_files = self.builder.build(
            scored,
            self.reader,
        )

        return [
            {
                "path": context_file.path,
                "content": context_file.content,
                "score": context_file.score,
            }
            for context_file in context_files
        ]

    async def build_context(
        self,
        query: str,
    ) -> list[dict[str, Any]]:
        """Construit le contexte pertinent pour une requête."""

        files = self._scan_files()

        direct_matches = self._find_direct_matches(
            files,
            query,
        )

        if direct_matches:
            return self._read_matches(
                direct_matches
            )

        return self._build_scored_context(
            files,
            query,
        )
