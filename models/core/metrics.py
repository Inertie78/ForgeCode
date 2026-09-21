# models/core/metrics.py

"""
Métriques d'appel LLM.

Ce module fournit deux objets :

    - CallMetrics : dataclass immutable décrivant les métriques
      d'un appel LLM (latence, TTFT, tokens, VRAM, RAM).

    - MetricsCollector : chronomètre + accumulateur de tokens
      utilisé par les call adapters (Ollama, llama.cpp) pour
      produire un CallMetrics à la fin d'un appel.

Design :
    - zéro dépendance externe (dataclass + stdlib uniquement) ;
    - immutable côté résultat (frozen dataclass) ;
    - mutable côté collecte (MetricsCollector) ;
    - sérialisable en dict pour logs / rapport de benchmark ;
    - safe par défaut : aucun champ obligatoire, tout a une valeur
      neutre (0 ou 0.0), donc un CallMetrics vide est toujours valide.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any, Optional


# ---------------------------------------------------------------------------
# CALL METRICS (résultat immutable)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CallMetrics:
    """
    Métriques d'un appel LLM.

    Toutes les valeurs sont dans des unités SI :

        latency_s         : durée totale de l'appel, en secondes
        ttft_s            : time-to-first-token, en secondes
                            (0.0 si non mesuré / non streaming)
        prompt_tokens     : tokens du prompt (0 si inconnu)
        completion_tokens : tokens générés (0 si inconnu)
        total_tokens      : somme prompt + completion
        tokens_per_s      : débit de génération (completion_tokens / latency_s)
                            0.0 si latency_s == 0
        vram_baseline_mb  : VRAM utilisée avant l'appel, en MiB
        vram_peak_mb      : VRAM maximale observée pendant l'appel, en MiB
        vram_delta_mb     : vram_peak_mb - vram_baseline_mb, en MiB
        ram_baseline_mb   : RAM du process avant l'appel, en MiB
        ram_peak_mb       : RAM maximale observée, en MiB
        ram_delta_mb      : ram_peak_mb - ram_baseline_mb, en MiB
    """

    latency_s: float = 0.0
    ttft_s: float = 0.0

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    tokens_per_s: float = 0.0

    vram_baseline_mb: int = 0
    vram_peak_mb: int = 0
    vram_delta_mb: int = 0

    ram_baseline_mb: int = 0
    ram_peak_mb: int = 0
    ram_delta_mb: int = 0

    # ---------------------------------------------------------------
    # SERIALISATION
    # ---------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Retourne une représentation dict sérialisable en JSON."""
        return asdict(self)

    @classmethod
    def empty(cls) -> "CallMetrics":
        """Retourne un CallMetrics vide (toutes valeurs neutres)."""
        return cls()


# ---------------------------------------------------------------------------
# METRICS COLLECTOR (mutable, utilisé par les call adapters)
# ---------------------------------------------------------------------------

@dataclass
class MetricsCollector:
    """
    Collecteur de métriques pour un appel LLM.

    Usage typique dans un call adapter :

        collector = MetricsCollector()
        collector.start()

        # ... appel LLM ...

        collector.record_prompt_tokens(prompt_tokens)
        collector.record_completion_tokens(completion_tokens)

        metrics = collector.finish()

    Le collector NE gère PAS la VRAM/RAM :
    c'est le rôle du VramSampler, qui est branché séparément et
    dont les pics sont injectés via set_vram() / set_ram().
    """

    # Chrono
    _start_time: Optional[float] = field(default=None, repr=False)
    _first_token_time: Optional[float] = field(default=None, repr=False)

    # Tokens (injectés par le backend après l'appel)
    prompt_tokens: int = 0
    completion_tokens: int = 0

    # VRAM / RAM (injectés par le VramSampler)
    vram_baseline_mb: int = 0
    vram_peak_mb: int = 0
    ram_baseline_mb: int = 0
    ram_peak_mb: int = 0

    # ---------------------------------------------------------------
    # CHRONO
    # ---------------------------------------------------------------

    def start(self) -> None:
        """Démarre le chrono global."""
        self._start_time = time.perf_counter()
        self._first_token_time = None

    def mark_first_token(self) -> None:
        """
        Enregistre le moment du premier token.

        Idempotent : un seul marquage est conservé (le premier).
        """
        if self._first_token_time is None:
            self._first_token_time = time.perf_counter()

    # ---------------------------------------------------------------
    # TOKENS
    # ---------------------------------------------------------------

    def record_prompt_tokens(self, value: int) -> None:
        self.prompt_tokens = max(0, int(value or 0))

    def record_completion_tokens(self, value: int) -> None:
        self.completion_tokens = max(0, int(value or 0))

    # ---------------------------------------------------------------
    # VRAM / RAM
    # ---------------------------------------------------------------

    def set_vram(self, baseline_mb: int, peak_mb: int) -> None:
        self.vram_baseline_mb = max(0, int(baseline_mb or 0))
        self.vram_peak_mb = max(self.vram_baseline_mb, int(peak_mb or 0))

    def set_ram(self, baseline_mb: int, peak_mb: int) -> None:
        self.ram_baseline_mb = max(0, int(baseline_mb or 0))
        self.ram_peak_mb = max(self.ram_baseline_mb, int(peak_mb or 0))

    # ---------------------------------------------------------------
    # FINALISATION
    # ---------------------------------------------------------------

    def finish(self) -> CallMetrics:
        """
        Fige les métriques et retourne un CallMetrics immutable.

        Safe : si start() n'a jamais été appelé, latency_s == 0.0.
        """
        if self._start_time is None:
            latency_s = 0.0
        else:
            latency_s = time.perf_counter() - self._start_time

        if self._first_token_time is None:
            ttft_s = 0.0
        else:
            ttft_s = self._first_token_time - (
                self._start_time or self._first_token_time
            )

        total_tokens = self.prompt_tokens + self.completion_tokens

        tokens_per_s = (
            self.completion_tokens / latency_s if latency_s > 0 else 0.0
        )

        vram_delta = max(0, self.vram_peak_mb - self.vram_baseline_mb)
        ram_delta = max(0, self.ram_peak_mb - self.ram_baseline_mb)

        return CallMetrics(
            latency_s=round(latency_s, 6),
            ttft_s=round(ttft_s, 6),
            prompt_tokens=self.prompt_tokens,
            completion_tokens=self.completion_tokens,
            total_tokens=total_tokens,
            tokens_per_s=round(tokens_per_s, 3),
            vram_baseline_mb=self.vram_baseline_mb,
            vram_peak_mb=self.vram_peak_mb,
            vram_delta_mb=vram_delta,
            ram_baseline_mb=self.ram_baseline_mb,
            ram_peak_mb=self.ram_peak_mb,
            ram_delta_mb=ram_delta,
        )
