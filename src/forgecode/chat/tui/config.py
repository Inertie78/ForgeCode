# chat/tui/config.py

"""Helpers de configuration pour la TUI."""
from __future__ import annotations

from pathlib import Path


def resolve_models_config() -> Path:
    """Résout le chemin de config/models.json (CWD puis package)."""
    cwd_cfg = Path("config/models.json")
    if cwd_cfg.is_file():
        return cwd_cfg
    try:
        import forgecode
        pkg_root = Path(forgecode.__file__).resolve().parent.parent
        pkg_cfg = pkg_root / "config" / "models.json"
        if pkg_cfg.is_file():
            return pkg_cfg
    except Exception:  # noqa: BLE001
        pass
    raise FileNotFoundError(
        "config/models.json introuvable. Lance ForgeCode depuis la racine "
        "du projet, ou définis FORGECODE_CONFIG pour un chemin absolu."
    )
