# agents/orchestrator/patch_pipeline/hasher.py

from __future__ import annotations

import hashlib
from pathlib import Path

from .constants import HASH_ALGORITHM


def hash_file(path: str | Path) -> str:
    """
    Calcule le SHA-256 du contenu canonique du fichier.

    Les fins de ligne CRLF et CR sont normalisées en LF pour
    garantir un hash stable cross-platform.
    """
    file_path = Path(path)

    with file_path.open("rb") as file:
        content = file.read()

    content = content.replace(b"\r\n", b"\n")
    content = content.replace(b"\r", b"\n")

    return hashlib.new(HASH_ALGORITHM, content).hexdigest()
