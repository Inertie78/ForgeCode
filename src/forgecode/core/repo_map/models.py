# core/repo_map/models.py

"""Modèles de données de la Repo Map (frozen dataclasses).

Les trois modèles sont volontairement minimaux et immuables :

- ``SymbolNode`` : un symbole du projet (fonction, classe, méthode).
- ``RepoMapEdge`` : une arête du graphe (import ou call).
- ``CallRef`` : une référence d'appel (avant résolution en edge).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SymbolKind = Literal["function", "class", "method"]
EdgeKind = Literal["import", "call"]


@dataclass(frozen=True)
class SymbolNode:
    """Un symbole extrait du projet.

    Attributes:
        file: Chemin relatif POSIX du fichier contenant le symbole.
        name: Nom qualifié (``"fn"`` pour une fonction top-level,
            ``"Cls.method"`` pour une méthode, ``"Cls"`` pour une classe).
        kind: Type du symbole.
        lineno: Numéro de ligne (1-indexé, depuis ``ast``).
        signature: Signature rendue (ex. ``"def fn(x: int) -> str"``),
            tronquée à ``MAX_SIGNATURE_LEN`` caractères.
    """

    file: str
    name: str
    kind: SymbolKind
    lineno: int
    signature: str


@dataclass(frozen=True)
class RepoMapEdge:
    """Une arête du graphe Repo Map.

    Attributes:
        source: Chemin du fichier source.
        target: Chemin du fichier cible.
        kind: ``"import"`` (signal primaire, depuis DependencyMapper)
            ou ``"call"`` (signal secondaire, depuis CallExtractor).
    """

    source: str
    target: str
    kind: EdgeKind


@dataclass(frozen=True)
class CallRef:
    """Une référence d'appel extraite du source (non résolue).

    Attributes:
        caller_file: Chemin du fichier contenant l'appel.
        caller_name: Nom qualifié du symbole appelant (``"Cls.method"``
            ou ``"fn"``).
        callee_name: Nom appelé, non résolu (nom simple ou qualifié
            tronqué au dernier segment : ``"foo.bar"`` → ``"bar"``).
        lineno: Ligne de l'appel.
    """

    caller_file: str
    caller_name: str
    callee_name: str
    lineno: int


__all__ = [
    "SymbolKind",
    "EdgeKind",
    "SymbolNode",
    "RepoMapEdge",
    "CallRef",
]
