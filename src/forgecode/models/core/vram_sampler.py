# models/core/vram_sampler.py

"""
Échantillonneur VRAM / RAM.

Ce module fournit un VramSampler qui échantillonne en arrière-plan :

    - la VRAM utilisée sur le GPU (via nvidia-smi)
    - la RAM du process courant (via psutil)

Il retourne deux valeurs par ressource :

    - baseline_mb : valeur au démarrage du sampler
    - peak_mb     : valeur maximale observée pendant la fenêtre

Design :
    - thread daemon, non-bloquant pour l'event loop ;
    - nvidia-smi optionnel : si absent, VRAM reste à 0 ;
    - psutil obligatoire : déjà dépendance de fait du projet
      (models/core/hardware.py, cli/commands/model_commands.py) ;
    - start()/stop() idempotents : safe à appeler plusieurs fois ;
    - stop() fait un join avec timeout court (1.0 s) pour ne
      jamais bloquer si le thread est coincé ;
    - aucune exception ne remonte : un sampler défaillant ne doit
      jamais faire échouer un appel LLM.

Usage typique :

    sampler = VramSampler(interval_s=0.2)
    sampler.start()
    try:
        # ... appel LLM ...
        pass
    finally:
        vram_baseline, vram_peak = sampler.stop_vram()
        ram_baseline, ram_peak = sampler.stop_ram()

Ou plus simplement :

    sampler = VramSampler()
    sampler.start()
    try:
        ...
    finally:
        snapshot = sampler.stop()
        # snapshot = {
        #     "vram_baseline_mb": ..., "vram_peak_mb": ...,
        #     "ram_baseline_mb": ...,  "ram_peak_mb": ...,
        # }
"""

from __future__ import annotations

from forgecode.core.logger import LoggerManager
import shutil
import subprocess
import threading
from dataclasses import dataclass
from typing import Optional

try:
    import psutil  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover
    psutil = None  # type: ignore[assignment]


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_INTERVAL_S = 0.2
NVIDIA_SMI_TIMEOUT_S = 1.0
THREAD_JOIN_TIMEOUT_S = 1.0

NVIDIA_SMI_QUERY = [
    "nvidia-smi",
    "--query-gpu=memory.used",
    "--format=csv,noheader,nounits",
]


# ---------------------------------------------------------------------------
# SNAPSHOT
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SamplerSnapshot:
    """
    Photo des pics VRAM/RAM sur la fenêtre d'échantillonnage.
    """

    vram_baseline_mb: int = 0
    vram_peak_mb: int = 0
    ram_baseline_mb: int = 0
    ram_peak_mb: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "vram_baseline_mb": self.vram_baseline_mb,
            "vram_peak_mb": self.vram_peak_mb,
            "ram_baseline_mb": self.ram_baseline_mb,
            "ram_peak_mb": self.ram_peak_mb,
        }


# ---------------------------------------------------------------------------
# HELPERS BAS NIVEAU
# ---------------------------------------------------------------------------

def _read_vram_used_mb() -> Optional[int]:
    """
    Lit la VRAM utilisée sur le GPU 0 via nvidia-smi.

    Retourne None si :
        - nvidia-smi absent
        - timeout
        - sortie non parsable

    Ne lève jamais d'exception.
    """
    if shutil.which("nvidia-smi") is None:
        return None

    try:
        out = subprocess.check_output(
            NVIDIA_SMI_QUERY,
            timeout=NVIDIA_SMI_TIMEOUT_S,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.SubprocessError, OSError):
        return None

    try:
        text = out.decode("utf-8", errors="ignore").strip()
    except Exception:
        return None

    if not text:
        return None

    # nvidia-smi renvoie une ligne par GPU. On prend le GPU 0.
    first_line = text.splitlines()[0].strip()

    try:
        return int(first_line)
    except (TypeError, ValueError):
        return None


def _read_process_ram_mb() -> Optional[int]:
    """
    Lit la RAM du process courant via psutil.

    Retourne None si psutil indisponible ou erreur.
    Ne lève jamais d'exception.
    """
    if psutil is None:
        return None

    try:
        proc = psutil.Process()
        rss_bytes = proc.memory_info().rss
        return int(rss_bytes // (1024 * 1024))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# VRAM SAMPLER
# ---------------------------------------------------------------------------

class VramSampler:
    """
    Échantillonne VRAM et RAM en arrière-plan.

    Thread-safe par conception : un seul thread producteur, les
    valeurs sont lues/écrites sous verrou léger (GIL suffit pour
    des int, mais on protège les transitions start/stop).
    """

    def __init__(self, interval_s: float = DEFAULT_INTERVAL_S) -> None:
        if interval_s <= 0:
            raise ValueError("interval_s must be > 0")

        self.interval_s = float(interval_s)

        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Valeurs mesurées
        self._vram_baseline_mb: int = 0
        self._vram_peak_mb: int = 0
        self._ram_baseline_mb: int = 0
        self._ram_peak_mb: int = 0

        # Pour éviter de spammer nvidia-smi si absent
        self._vram_supported: Optional[bool] = None

    # ---------------------------------------------------------------
    # CYCLE DE VIE
    # ---------------------------------------------------------------

    def start(self) -> None:
        """
        Démarre l'échantillonnage.

        Idempotent : si déjà démarré, ne fait rien.
        """
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return

            # Reset
            self._stop_event.clear()
            self._vram_supported = None

            # Baseline
            self._vram_baseline_mb = _read_vram_used_mb() or 0
            self._vram_peak_mb = self._vram_baseline_mb
            self._ram_baseline_mb = _read_process_ram_mb() or 0
            self._ram_peak_mb = self._ram_baseline_mb

            self._thread = threading.Thread(
                target=self._loop,
                name="VramSampler",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> SamplerSnapshot:
        """
        Arrête l'échantillonnage et retourne un snapshot.

        Idempotent : si déjà arrêté, retourne le dernier snapshot.

        Ne bloque pas plus de THREAD_JOIN_TIMEOUT_S.
        """
        with self._lock:
            thread = self._thread

        if thread is not None and thread.is_alive():
            self._stop_event.set()
            thread.join(timeout=THREAD_JOIN_TIMEOUT_S)

        with self._lock:
            self._thread = None

            return SamplerSnapshot(
                vram_baseline_mb=self._vram_baseline_mb,
                vram_peak_mb=self._vram_peak_mb,
                ram_baseline_mb=self._ram_baseline_mb,
                ram_peak_mb=self._ram_peak_mb,
            )

    # ---------------------------------------------------------------
    # BOUCLE INTERNE
    # ---------------------------------------------------------------

    def _loop(self) -> None:
        """
        Boucle d'échantillonnage.

        Tourne jusqu'à ce que stop_event soit positionné.
        Ne lève jamais d'exception.
        """
        try:
            while not self._stop_event.is_set():
                self._sample_once()

                # Attente interruptible
                if self._stop_event.wait(timeout=self.interval_s):
                    break
        except Exception as exc:  # pragma: no cover
            logger.debug("VramSampler loop error: %s", exc)

    def _sample_once(self) -> None:
        """
        Un tick d'échantillonnage.

        - mesure VRAM si supporté
        - mesure RAM
        - met à jour les pics
        """
        # VRAM
        if self._vram_supported is not False:
            vram = _read_vram_used_mb()
            if vram is None:
                self._vram_supported = False
            else:
                self._vram_supported = True
                with self._lock:
                    self._vram_peak_mb = max(self._vram_peak_mb, vram)

        # RAM
        ram = _read_process_ram_mb()
        if ram is not None:
            with self._lock:
                self._ram_peak_mb = max(self._ram_peak_mb, ram)
    # ---------------------------------------------------------------
    # CONTEXT MANAGER (confort)
    # ---------------------------------------------------------------

    def __enter__(self) -> "VramSampler":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()


# ---------------------------------------------------------------------------
# HELPERS D'INTÉGRATION (utilisés par les call adapters)
# ---------------------------------------------------------------------------

def sample_call(
    interval_s: float = DEFAULT_INTERVAL_S,
):
    """
    Retourne un context manager qui yield un VramSampler.

    Usage :

        with sample_call() as sampler:
            # ... appel LLM ...
            pass
        snapshot = sampler.stop()  # déjà appelé par __exit__

    Note : stop() est appelé automatiquement par __exit__.
    Pour récupérer le snapshot, utiliser sampler.stop() APRÈS
    la sortie du with, ce qui est idempotent.
    """
    return VramSampler(interval_s=interval_s)
