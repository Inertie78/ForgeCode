# models/core/config_loader.py

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def load_config(path: str | Path) -> Dict[str, Any]:
    """
    Charge et parse le fichier de configuration JSON des modèles.

    Ne connaît rien de ModelManager ni des backends.
    """
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)

    if "models" not in data or not isinstance(data["models"], list):
        raise ValueError(f"Invalid models config in {p}: missing 'models' list")

    return data
