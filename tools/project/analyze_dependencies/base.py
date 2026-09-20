# tools/project/analyze_dependencies/base.py

"""Contrat commun à tous les parsers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from .models import ParseResult


class DependencyParser(ABC):
    """
    Classe de base pour tous les parsers de dépendances.

    Chaque parser :
        - déclare un ou plusieurs filenames qu'il sait traiter
        - implémente `parse(path) -> ParseResult`
    """

    #: Nom(s) de fichier que ce parser sait traiter
    filenames: tuple[str, ...] = ()

    @abstractmethod
    async def parse(self, path: Path) -> ParseResult:
        """
        Parse le fichier de dépendances.

        Args:
            path: Chemin absolu du fichier à parser.

        Returns:
            ParseResult avec dependencies et dev_dependencies.

        Raises:
            Exception: si le parsing échoue (le tool gère le fallback).
        """


__all__ = ["DependencyParser"]
