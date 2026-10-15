# models/core/hardware.py

import psutil
import torch


def detect_hardware() -> dict:
    """Détection GPU / VRAM / RAM."""
    vram_gb = None
    if torch.cuda.is_available():
        props = torch.cuda.get_device_properties(0)
        vram_gb = props.total_memory / (1024**3)

    ram_gb = psutil.virtual_memory().total / (1024**3)

    return {
        "has_gpu": torch.cuda.is_available(),
        "vram_gb": vram_gb,
        "ram_gb": ram_gb,
    }
