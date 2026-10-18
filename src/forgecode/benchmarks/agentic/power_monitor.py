# benchmarks/agentic/power_monitor.py

"""
Mesure de consommation électrique pendant les benchs.

- GPU : via NVML (NVIDIA Management Library) — mesure exacte en Joules
- CPU : estimation via TDP × temps × facteur de charge

Limites :
- NVML mesure le GPU TOTAL (toutes apps confondues).
- Le CPU est estimé (TDP × 0.7). Non exact mais cohérent.
- Les valeurs ne sont PAS comparables entre machines.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterator, Optional

try:
    import pynvml
    HAS_NVML = True
except ImportError:
    HAS_NVML = False


# ---------------------------------------------------------------------------
# CONSTANTES (à adapter selon ta machine)
# ---------------------------------------------------------------------------

CPU_TDP_W = 105.0       # Ryzen 7600X
GPU_TDP_W = 170.0       # RTX 3060

CPU_LOAD_FACTOR = 0.7
GPU_LOAD_FACTOR = 0.85

GPU_INDEX = 0


# ---------------------------------------------------------------------------
# DATACLASS
# ---------------------------------------------------------------------------


@dataclass
class PowerMeasurement:
    """Consommation mesurée sur une période."""

    gpu_wh: float = 0.0
    cpu_wh: float = 0.0
    total_wh: float = 0.0
    duration_s: float = 0.0
    gpu_avg_w: float = 0.0
    cpu_avg_w: float = 0.0
    measured_gpu: bool = False

    def to_dict(self) -> dict:
        """Sérialise pour le JSON."""
        return {
            "gpu_wh": round(self.gpu_wh, 6),
            "cpu_wh": round(self.cpu_wh, 6),
            "total_wh": round(self.total_wh, 6),
            "duration_s": round(self.duration_s, 3),
            "gpu_avg_w": round(self.gpu_avg_w, 2),
            "cpu_avg_w": round(self.cpu_avg_w, 2),
            "measured_gpu": self.measured_gpu,
        }


# ---------------------------------------------------------------------------
# NVML HELPERS
# ---------------------------------------------------------------------------


def _init_nvml() -> Optional[Any]:
    """Initialise NVML et retourne le handle GPU.

    The handle is opaque (`_Pointer[struct_c_nvmlDevice_t]` in
    pynvml stubs). We type it as `Any` to avoid coupling to the
    internal struct.
    """
    if not HAS_NVML:
        return None
    try:
        pynvml.nvmlInit()
        return pynvml.nvmlDeviceGetHandleByIndex(GPU_INDEX)
    except Exception:  # noqa: BLE001 — pylint: disable=broad-except
        return None


def _get_gpu_energy_mj(handle: Any) -> Optional[int]:
    """Retourne l'énergie GPU cumulée en millijoules."""
    try:
        return pynvml.nvmlDeviceGetTotalEnergyConsumption(handle)
    except Exception:  # noqa: BLE001 — pylint: disable=broad-except
        return None


def _shutdown_nvml() -> None:
    """Ferme NVML proprement."""
    if not HAS_NVML:
        return
    try:
        pynvml.nvmlShutdown()
    except Exception:  # noqa: BLE001 — pylint: disable=broad-except
        pass


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


@contextmanager
def measure_power() -> Iterator[PowerMeasurement]:
    """
    Context manager qui mesure la consommation électrique.

    Usage:
        with measure_power() as m:
            ... # exécution du bench
        print(m.total_wh)
    """
    import time  # pylint: disable=import-outside-toplevel

    handle = _init_nvml()
    start_time = time.time()

    start_gpu_mj: Optional[int] = None
    if handle is not None:
        start_gpu_mj = _get_gpu_energy_mj(handle)

    measurement = PowerMeasurement()

    try:
        yield measurement
    finally:
        duration = time.time() - start_time
        measurement.duration_s = duration

        # GPU (NVML)
        if handle is not None and start_gpu_mj is not None:
            end_gpu_mj = _get_gpu_energy_mj(handle)
            if end_gpu_mj is not None:
                gpu_j = (end_gpu_mj - start_gpu_mj) / 1000.0
                measurement.gpu_wh = gpu_j / 3600.0
                measurement.gpu_avg_w = (
                    gpu_j / duration if duration > 0 else 0.0
                )
                measurement.measured_gpu = True

        # GPU fallback (estimation)
        if not measurement.measured_gpu:
            gpu_avg_w = GPU_TDP_W * GPU_LOAD_FACTOR
            gpu_j = gpu_avg_w * duration
            measurement.gpu_wh = gpu_j / 3600.0
            measurement.gpu_avg_w = gpu_avg_w

        # CPU (estimation)
        cpu_avg_w = CPU_TDP_W * CPU_LOAD_FACTOR
        cpu_j = cpu_avg_w * duration
        measurement.cpu_wh = cpu_j / 3600.0
        measurement.cpu_avg_w = cpu_avg_w

        # Total
        measurement.total_wh = measurement.gpu_wh + measurement.cpu_wh

        if handle is not None:
            _shutdown_nvml()


__all__ = ["PowerMeasurement", "measure_power"]
