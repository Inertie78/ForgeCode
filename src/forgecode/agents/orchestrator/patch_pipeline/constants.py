# agents/orchestrator/patch_pipeline/constants.py

from __future__ import annotations

# Constantes du pipeline de patches.

# Noms des tools requis
GENERATE_TOOL_NAME = "generate_patch_from_instructions"
APPLY_TOOL_NAME = "apply_patch"

# Valeurs par défaut
DEFAULT_MIN_SCORE = 80.0

# Limites de hash
HASH_ALGORITHM = "sha256"

# Marqueurs de fences markdown
CODE_FENCE = "```"
LANGUAGE_TAGS = frozenset({"python", "python3", "diff", "patch", "text"})

# Marqueur /dev/null dans un unified diff
DEV_NULL = "/dev/null"
