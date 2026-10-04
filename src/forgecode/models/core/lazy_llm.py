# models/core/lazy_llm.py

"""
LazyLLM — proxy LLM qui charge le vrai modèle à la première utilisation.

Problème résolu :
    Charger tous les LLM au build_orchestrator sature la VRAM et
    provoque des crashes OOM / segfaults quand plusieurs backends
    (Ollama + llama_cpp) coexistent.

Solution :
    Le proxy ne consomme AUCUNE VRAM tant qu'aucune méthode
    d'inférence (complete/stream_completion/embed) n'est appelée.
    Au premier appel, il demande au ModelManager de charger le
    modèle associé à son rôle. Aux appels suivants, il réutilise
    l'instance réelle SI elle est toujours vivante (non closed).

    Si l'instance a été évincée (mono-instance) puis closed,
    le proxy recharge automatiquement au prochain appel.
"""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    AsyncIterator,
    Dict,
    List,
    Optional,
    cast,
)

from .base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    LLMConfig,
)

if TYPE_CHECKING:
    from .metrics import CallMetrics


class LazyLLM(BaseLLM):
    """
    Proxy LLM qui charge le vrai modèle à la première utilisation.

    - `role`     : rôle métier (planner, coding, reviewer…)
    - `manager`  : ModelManager pour charger via get_by_role()
    - `config`   : LLMConfig du rôle, pour build_request sans charger
    """

    def __init__(
        self,
        role: str,
        manager: Any,
        config: LLMConfig,
    ) -> None:
        super().__init__(config)
        self._role = role
        self._manager = manager
        self._config = config
        self._real: Optional[BaseLLM] = None

    # ------------------------------------------------------------------
    # PROPRIÉTÉS
    # ------------------------------------------------------------------

    @property
    def role(self) -> str:
        return self._role

    @property
    def is_loaded(self) -> bool:
        """True si le LLM réel est chargé ET vivant."""
        real = self._real
        if real is None:
            return False
        return not getattr(real, "_closed", False)

    # ------------------------------------------------------------------
    # CHARGEMENT
    # ------------------------------------------------------------------

    def _ensure_loaded(self) -> BaseLLM:
        """
        Retourne le LLM réel, en le (re)chargeant si nécessaire.

        Recharge si :
            - jamais chargé
            - évincé (instance closed par le loader)
        """
        real = self._real
        if real is not None and not getattr(real, "_closed", False):
            return real

        # (Re)chargement via le manager — applique la politique mono-instance
        real = self._manager.get_by_role(self._role)
        if real is None:
            raise RuntimeError(
                f"[LazyLLM] No model available for role '{self._role}'"
            )
        self._real = real
        return real

    # ------------------------------------------------------------------
    # BUILD REQUEST (ne charge PAS)
    # ------------------------------------------------------------------

    def build_request(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools: Any = None,
        tool_choice: Any = None,
    ) -> CompletionRequest:
        """
        Construit une requête SANS déclencher de chargement.

        Utilise la LLMConfig stockée (récupérée via
        ModelManager.get_config_for_role). C'est critique pour que
        les outils qui font build_request() en amont d'un run()
        ne forcent pas le chargement inutilement.
        """
        return CompletionRequest(
            system_prompt=system_prompt,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            config=self._config,
        )

    # ------------------------------------------------------------------
    # INFÉRENCE (charge à la demande)
    # ------------------------------------------------------------------

    async def complete(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        real = self._ensure_loaded()
        return await real.complete(request)

    def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        """
        Délègue le streaming au backend réellement chargé.

        Retourne directement un ``AsyncIterator[str]`` afin de
        rester compatible avec le contrat de ``BaseLLM`` (qui n'est
        pas une coroutine) tout en conservant la souplesse
        nécessaire pour absorber les backends dont le
        ``stream_completion`` est lui-même un async generator.
        """

        async def _impl() -> AsyncIterator[str]:
            real = self._ensure_loaded()
            result: Any = real.stream_completion(request)

            # pyright voit `async def ... -> AsyncIterator` comme une
            # coroutine. En pratique, `stream_completion` est un async
            # generator qui retourne directement un AsyncIterator.
            # On gère les deux cas pour satisfaire pyright ET
            # fonctionner à l'exécution.
            if hasattr(result, "__await__"):
                result = await result

            iterator: AsyncIterator[str] = cast(
                AsyncIterator[str], result
            )
            async for chunk in iterator:
                yield chunk

        return _impl()

    async def embed(
        self, request: EmbeddingsRequest
    ) -> EmbeddingsResponse:
        real = self._ensure_loaded()
        return await real.embed(request)

    # ------------------------------------------------------------------
    # MÉTRIQUES (délégation si chargé, sinon no-op)
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, int]:
        real = self._real
        if real is not None:
            return real.get_stats()
        return {}

    def get_metrics(self) -> Optional["CallMetrics"]:
        real = self._real
        if real is not None:
            return real.get_metrics()
        return None

    def set_metrics(self, metrics: "CallMetrics") -> None:
        real = self._real
        if real is not None:
            real.set_metrics(metrics)

    # ------------------------------------------------------------------
    # DEBUG
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        state = "loaded" if self.is_loaded else "lazy"
        return f"<LazyLLM role={self._role!r} state={state}>"
