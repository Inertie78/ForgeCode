# tools/base_tool.py
# pylint: disable=unnecessary-ellipsis
#
# Note : les `...` dans les Protocols sont l'idiome standard Python
# (PEP 544). Pylint les signale comme "unnecessary" mais c'est un
# faux positif reconnu — d'où le disable ci-dessus.

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, Field


# ============================================================================
# PROTOCOLS
# ============================================================================


class SandboxProtocol(Protocol):
    """
    Interface minimale attendue par les tools.

    Une SandboxManager concrète doit fournir :
        - root
        - resolve(path)
    """

    @property
    def root(self) -> Path:
        """Racine de la sandbox."""
        ...

    def resolve(self, path: str) -> Path:
        """
        Résout un chemin à l'intérieur de la sandbox.

        Une implémentation doit empêcher toute évasion
        hors de la racine de la sandbox.
        """
        ...


class ToolContextProtocol(Protocol):
    """
    Contexte partagé entre les tools ForgeCode.

    Le contexte peut ne pas être disponible pour certains
    tests ou certains tools indépendants de la sandbox.

    Les attributs sont exposés en lecture seule afin de permettre
    une compatibilité structurelle correcte avec les Protocols.
    """

    @property
    def sandbox(self) -> SandboxProtocol | None:
        """Sandbox associée au contexte."""
        ...

    @property
    def registry(self) -> Any:
        """Registre des tools."""
        ...

    @property
    def workspace_root(self) -> str | Path | None:
        """Racine du workspace."""
        ...


# ============================================================================
# TOOL RESULT
# ============================================================================


class ToolResult(BaseModel):
    """
    Résultat standardisé retourné par les tools ForgeCode.
    """

    success: bool = Field(
        ...,
        description="Indique si le tool a réussi.",
    )

    output: Any = Field(
        default=None,
        description="Résultat principal du tool.",
    )

    error: str | None = Field(
        default=None,
        description="Message d'erreur éventuel.",
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Informations additionnelles.",
    )


# ============================================================================
# BASE TOOL
# ============================================================================


class Tool(ABC):
    """
    Classe de base de tous les tools ForgeCode.

    Contrat :
        - chaque tool possède un nom ;
        - chaque tool peut recevoir un contexte ;
        - chaque tool peut accéder à une sandbox typée ;
        - chaque tool expose une méthode run() asynchrone ;
        - run() retourne toujours un ToolResult.
    """

    name: str = "unnamed_tool"

    description: str = "No description provided."

    def __init__(
        self,
        context: ToolContextProtocol | None = None,
    ) -> None:
        self.context = context

    # ------------------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------------------

    def get_context(self) -> ToolContextProtocol | None:
        """
        Retourne le contexte partagé du tool.
        """

        return self.context

    def get_sandbox(self) -> SandboxProtocol | None:
        """
        Retourne la sandbox si elle est disponible.
        """

        context = self.context

        if context is None:
            return None

        return context.sandbox

    def require_sandbox(self) -> SandboxProtocol:
        """
        Retourne une sandbox valide.

        Lève RuntimeError si le contexte ou la sandbox
        ne sont pas disponibles.
        """

        sandbox = self.get_sandbox()

        if sandbox is None:
            raise RuntimeError(
                f"{self.__class__.__name__}: "
                "sandbox is not initialized"
            )

        return sandbox

    def get_registry(self) -> Any | None:
        """
        Retourne le registre des tools s'il est disponible.
        """

        context = self.context

        if context is None:
            return None

        return context.registry

    def require_registry(self) -> Any:
        """
        Retourne le registre ou lève RuntimeError.
        """

        registry = self.get_registry()

        if registry is None:
            raise RuntimeError(
                f"{self.__class__.__name__}: "
                "registry is not initialized"
            )

        return registry

    # ------------------------------------------------------------------
    # EXECUTION
    # ------------------------------------------------------------------

    @abstractmethod
    async def run(self, *args: Any, **kwargs: Any) -> ToolResult:
        """
        Exécute le tool.

        Tous les tools ForgeCode doivent implémenter cette méthode
        avec une fonction async et retourner un ToolResult.
        """

        raise NotImplementedError
