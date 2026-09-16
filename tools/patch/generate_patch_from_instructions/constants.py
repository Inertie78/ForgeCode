# tools/patch/generate_patch_from_instructions/constants.py

from __future__ import annotations

# Constantes pour GeneratePatchFromInstructionsTool.
# Tokens de transport à retirer des réponses LLM
INVALID_TOKENS = (
    "<|im_end|>",
    "<|im_start|>",
    "<|endoftext|>",
    "<|im_sep|>",
)

# Sous-ensemble utilisé pour rejeter une réponse contenant un token résiduel
REJECT_TOKENS = (
    "<|im_end|>",
    "<|im_start|>",
    "<|endoftext|>",
)

# Marqueurs de prompt qui apparaissent parfois dans la réponse LLM
PROMPT_MARKERS = (
    "Code actuel :",
    "Instructions :",
    "Retourne UNIQUEMENT",
    "Fichier :",
    "IMPORTANT",
)

# Fence markdown
CODE_FENCE = "```"

# Rôles de modèles à essayer dans l'ordre (après "coding")
FALLBACK_MODEL_ROLES = ("architect", "reasoning", "general")

# Rôle prioritaire pour la génération de patches
PREFERRED_ROLE = "coding"
