# agents/specialized/debugger/constants.py

from __future__ import annotations

# Constantes du DebuggerAgent.
# Tokens de transport à nettoyer dans les réponses LLM
TRANSPORT_TOKENS = (
    "<|im_end|>",
    "<|im_start|>",
    "<|endoftext|>",
)

# Fences markdown
JSON_FENCE = "```json"
PLAIN_FENCE = "```"

# Noms de tools liés aux patches
PATCH_TOOL_NAMES = frozenset({
    "generate_patch_from_instructions",
    "apply_patch",
})

# Mots-clés qui déclenchent la détection patch
PATCH_KEYWORDS = ("patch", "patch pipeline", "patch generation")
PATCH_INPUT_KEYWORDS = ("patch", "generate patch", "apply patch")

# Types d'erreur bloquants
INVALID_AST_ERROR = "invalid_ast"
