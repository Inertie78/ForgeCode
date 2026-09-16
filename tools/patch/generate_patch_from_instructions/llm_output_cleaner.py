# tools/patch/generate_patch_from_instructions/llm_output_cleaner.py

from __future__ import annotations

from .constants import CODE_FENCE, INVALID_TOKENS, PROMPT_MARKERS


# ---------------------------------------------------------
# Étapes de nettoyage (chacune reçoit et retourne str)
# ---------------------------------------------------------

def _remove_tokens(code: str) -> str:
    """Retire les tokens de transport."""
    for token in INVALID_TOKENS:
        code = code.replace(token, "")
    return code


def _normalize_newlines(code: str) -> str:
    """Normalise les fins de ligne en LF."""
    return code.replace("\r\n", "\n").replace("\r", "\n")


def _remove_prompt_and_fences(lines: list[str]) -> list[str]:
    """
    Retire les lignes de prompt et les fences markdown.
    """
    cleaned: list[str] = []
    skip_next = False

    for line in lines:
        stripped = line.strip()

        # Marqueurs de prompt : skip la ligne suivante
        if any(marker in stripped for marker in PROMPT_MARKERS):
            skip_next = True
            continue

        # Fences markdown : juste skip la ligne
        if stripped.startswith(CODE_FENCE):
            continue

        if skip_next:
            skip_next = False
            continue

        cleaned.append(line)

    return cleaned

def _keep_from_first_def(code: str) -> str:
    """
    Ne garde que la portion à partir du premier 'def '.
    """
    lines = code.splitlines()
    in_code = False
    kept: list[str] = []

    for line in lines:
        if not in_code and line.strip().startswith("def "):
            in_code = True

        if in_code:
            kept.append(line)

    if kept:
        return "\n".join(kept)

    return code


def _fallback_from_def_split(text: str) -> str:
    """
    Fallback : si le nettoyage a vidé le code, essayer de
    récupérer à partir du dernier 'def '.
    """
    parts = text.split("def ")
    if len(parts) <= 1:
        return ""

    code = "def " + parts[-1]
    for token in INVALID_TOKENS:
        code = code.replace(token, "")
    return code.strip()


# ---------------------------------------------------------
# Orchestrateur
# ---------------------------------------------------------

def clean_llm_output(text: str | None) -> str:
    """
    Nettoie la sortie LLM pour ne garder que le code source.

    Accepte None (le LLM peut ne rien retourner).

    Étapes :
        1. Normalisation des newlines
        2. Suppression des tokens de transport
        3. Suppression des lignes de prompt et fences
        4. Troncature à partir du premier 'def '
        5. Fallback si vide
    """
    if not isinstance(text, str):
        return ""

    code = _normalize_newlines(text)
    if not code:
        return ""

    code = _remove_tokens(code)

    lines = code.splitlines(keepends=True)
    lines = _remove_prompt_and_fences(lines)
    code = "".join(lines)

    code = _keep_from_first_def(code)

    if not code.strip():
        code = _fallback_from_def_split(text)

    return code
