# tools/system/extract_to_file/prompt_builder.py

"""
Construction des prompts pour le tool extract_to_file.

Différence clé avec generate_patch_from_instructions :
    - Ce dernier demande "réécris le fichier complet" → mode patch
    - extract_to_file demande "produis UNIQUEMENT le contenu extrait"
      → mode création de fichier

Le prompt est volontairement très explicite sur :
    1. Ce qu'il faut extraire (entités précises)
    2. Ce qu'il ne faut PAS inclure (le reste du fichier source)
    3. Le format de sortie (code Python pur, pas de fences, pas d'explications)
    4. Les imports nécessaires au code extrait

Note technique :
    On utilise des placeholders de template PERSONNALISÉS ({{« language »}})
    au lieu de {language} car le prompt contient du code d'exemple avec
    des f-strings ({amount}, {name}) qui casseraient str.format().
"""

from __future__ import annotations


# ============================================================================
# MARQUEURS DE TEMPLATE (placeholders personnalisés)
# ============================================================================

_LANG_PLACEHOLDER = "§LANG§"
_SOURCE_PLACEHOLDER = "§SOURCE§"
_TARGET_PLACEHOLDER = "§TARGET§"
_SOURCE_CONTENT_PLACEHOLDER = "§SOURCE_CONTENT§"
_INSTRUCTIONS_PLACEHOLDER = "§INSTRUCTIONS§"


# ============================================================================
# PROMPT SYSTÈME
# ============================================================================

_SYSTEM_TEMPLATE = (
    "You are an expert code extraction assistant.\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "YOUR TASK\n"
    "═══════════════════════════════════════════════════════════════\n"
    "You receive:\n"
    "  - A SOURCE file (the current code)\n"
    "  - EXTRACTION INSTRUCTIONS (what to extract from it)\n"
    "  - A TARGET filename (where the extracted code will live)\n"
    "\n"
    "You MUST produce the COMPLETE content of the TARGET file.\n"
    "The TARGET file contains ONLY the extracted entities, nothing else.\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "CRITICAL RULES — READ CAREFULLY\n"
    "═══════════════════════════════════════════════════════════════\n"
    "1. Return ONLY the extracted code, NOT the entire source file.\n"
    "2. Include ALL necessary imports for the extracted entities\n"
    "   (e.g., if you extract a class using @dataclass, include\n"
    "   `from dataclasses import dataclass`).\n"
    "3. PRESERVE the exact behavior of the extracted entities.\n"
    "4. Do NOT include code that is NOT part of the extraction.\n"
    "5. Do NOT wrap the output in Markdown fences.\n"
    "6. Do NOT add explanations, comments, or extra text.\n"
    "7. The output MUST be a valid, complete module in the target language.\n"
    "8. If the extraction produces no code, return empty content.\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "EXAMPLE\n"
    "═══════════════════════════════════════════════════════════════\n"
    "SOURCE file (monolith.py):\n"
    "\n"
    "    import re\n"
    "    from dataclasses import dataclass\n"
    "\n"
    "    @dataclass\n"
    "    class User:\n"
    "        email: str\n"
    "        def is_valid(self) -> bool:\n"
    "            return '@' in self.email\n"
    "\n"
    "    @dataclass\n"
    "    class Product:\n"
    "        sku: str\n"
    "        price: float\n"
    "\n"
    "    def format_currency(amount: float) -> str:\n"
    "        return str(round(amount, 2))\n"
    "\n"
    "EXTRACTION INSTRUCTIONS: 'the User class only'\n"
    "\n"
    "TARGET file (models.py) — you MUST return:\n"
    "\n"
    "    from dataclasses import dataclass\n"
    "\n"
    "    @dataclass\n"
    "    class User:\n"
    "        email: str\n"
    "        def is_valid(self) -> bool:\n"
    "            return '@' in self.email\n"
    "\n"
    "NOT this (do NOT include Product or format_currency):\n"
    "\n"
    "    import re\n"
    "    from dataclasses import dataclass\n"
    "\n"
    "    @dataclass\n"
    "    class User: ...\n"
    "    @dataclass\n"
    "    class Product: ...\n"
    "    def format_currency(...): ...\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "BEFORE RESPONDING, VERIFY\n"
    "═══════════════════════════════════════════════════════════════\n"
    "☐ Does my output contain ONLY the extracted entities?\n"
    "☐ Does my output contain the necessary imports?\n"
    "☐ Is my output valid, complete code in the target language?\n"
    "☐ Does my output have NO Markdown fences, NO explanations?\n"
    "\n"
    "If any answer is NO, rewrite your output before responding.\n"
    "\n"
    "Language: " + _LANG_PLACEHOLDER
)


# ============================================================================
# PROMPT UTILISATEUR
# ============================================================================

_USER_TEMPLATE = (
    "═══════════════════════════════════════════════════════════════\n"
    "SOURCE FILE (to extract from):\n"
    "═══════════════════════════════════════════════════════════════\n"
    "Path: " + _SOURCE_PLACEHOLDER + "\n"
    "\n"
    + _SOURCE_CONTENT_PLACEHOLDER + "\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "EXTRACTION INSTRUCTIONS\n"
    "═══════════════════════════════════════════════════════════════\n"
    + _INSTRUCTIONS_PLACEHOLDER + "\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "TARGET FILE: " + _TARGET_PLACEHOLDER + "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "Now produce the COMPLETE content of " + _TARGET_PLACEHOLDER + ".\n"
    "Remember:\n"
    "  - Extract ONLY the requested entities.\n"
    "  - Include necessary imports.\n"
    "  - No Markdown fences. No explanations. No extra text."
)


# ============================================================================
# API PUBLIQUE
# ============================================================================


def build_system_prompt(language: str) -> str:
    """Construit le system prompt pour l'extraction."""
    return _SYSTEM_TEMPLATE.replace(_LANG_PLACEHOLDER, language)


def build_user_prompt(
    source: str,
    target: str,
    source_content: str,
    instructions: str,
) -> str:
    """Construit le user prompt pour l'extraction."""
    return (
        _USER_TEMPLATE
        .replace(_SOURCE_PLACEHOLDER, source)
        .replace(_TARGET_PLACEHOLDER, target)
        .replace(_SOURCE_CONTENT_PLACEHOLDER, source_content)
        .replace(_INSTRUCTIONS_PLACEHOLDER, instructions)
    )


__all__ = ["build_system_prompt", "build_user_prompt"]
