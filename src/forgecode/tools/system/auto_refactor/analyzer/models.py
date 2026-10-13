# tools/system/auto_refactor/analyzer/models.py

"""Dataclasses de l'analyse."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FunctionContext:
    """Contexte d'une fonction (method / classmethod / staticmethod / top-level)."""

    is_method: bool = False
    is_classmethod: bool = False
    is_staticmethod: bool = False
    class_name: Optional[str] = None

    @property
    def helper_call_prefix(self) -> str:
        """Préfixe d'appel du helper selon le contexte."""
        if self.is_staticmethod:
            return ""
        if self.is_classmethod:
            return "cls."
        if self.is_method:
            return "self."
        return ""


@dataclass
class Guard:
    """Un `if <cond>: return <val>` (guard d'entrée)."""

    test_src: str
    return_src: str
    lineno: int


@dataclass
class Region:
    """
    Une région extraite d'une fonction complexe (dette #29-bis).

    Une région = un setup optionnel + un groupe de guards consécutifs.
    """

    setup_source: str = ""
    guards: list[Guard] = field(default_factory=list)
    inherited_setups: list[str] = field(default_factory=list)


@dataclass
class FunctionPattern:
    """Résultat de l'analyse d'une fonction."""

    name: str
    qualname: str
    lineno: int
    end_lineno: int

    complexity: int
    rank: str

    context: FunctionContext = field(default_factory=FunctionContext)

    is_splittable: bool = False
    guards: list[Guard] = field(default_factory=list)
    body_source: str = ""

    regions: list[Region] = field(default_factory=list)

    skip_reason: Optional[str] = None
