# models/core/hardware.py

"""Détection matérielle (GPU / VRAM / RAM).

`torch` est importé paresseusement : il ne doit PAS être chargé à
l'import du module. Sinon, tout import de `forgecode.models.core.hardware`
(par exemple via `forgecode.cli.app`) charge torch (~500 MB) dès la
collecte pytest, ce qui provoque un OOM cumulatif sans --forked.

`torch` reste une dépendance de l'extra `[gpu]` : le module doit
pouvoir être importé sans torch installé. `detect_hardware()` lève
alors une erreur claire si torch est absent.
"""

from __future__ import annotations

import psutil


def _import_torch():
    """Import paresseux de torch.

    Évite de charger torch (~500 MB) à l'import du module. torch
    n'est nécessaire que pour `torch.cuda.*` dans `detect_hardware()`.

    Raises:
        ImportError: si torch n'est pas installé (extra [gpu] absent).
    """
    import torch  # noqa: PLC0415 — lazy import volontaire

    return torch


def detect_hardware() -> dict:
    """Détection GPU / VRAM / RAM.

    Returns:
        Un dict avec ``has_gpu`` (bool), ``vram_gb`` (float | None)
        et ``ram_gb`` (float).

    Raises:
        ImportError: si torch n'est pas installé (extra [gpu] absent).
            Le message indique comment installer l'extra.
    """
    try:
        torch = _import_torch()
    except ImportError as exc:
        raise ImportError(
            "torch est requis pour detect_hardware(). "
            "Installez l'extra [gpu] : pip install -e '.[gpu]'"
        ) from exc

    vram_gb = None
    has_gpu = torch.cuda.is_available()
    if has_gpu:
        props = torch.cuda.get_device_properties(0)
        vram_gb = props.total_memory / (1024**3)

    ram_gb = psutil.virtual_memory().total / (1024**3)

    return {
        "has_gpu": has_gpu,
        "vram_gb": vram_gb,
        "ram_gb": ram_gb,
    }
