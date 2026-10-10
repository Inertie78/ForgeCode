# tools/patch/generate_patch_from_instructions/llm_output_cleaner.py

from __future__ import annotations

import ast

from .constants import CODE_FENCE, INVALID_TOKENS, PROMPT_MARKERS


# ---------------------------------------------------------
# Étapes de nettoyage (chacune reçoit et retourne str)
# ---------------------------------------------------------

def looks_like_fragment(
    code: str,
    old_code: str,
    instructions: str = "",
) -> bool:
    """
    Détecte si `code` est un fragment plutôt qu'un fichier complet.

    Critères (conservateurs) :
        - Le code est beaucoup plus court que l'original (< 50%) alors
          que l'original était non trivial.
        - SAUF si l'instruction demande explicitement une réduction
          (remove, delete, extract, extrait, supprime, retire).

    Note : les anciens critères "indentation orpheline" et "perte
    d'entités top-level" ont été retirés — ils produisaient des faux
    positifs sur des fichiers valides (ex : classe avec méthode
    ajoutée, import déplacé dans une méthode).

    Args:
        code         : sortie nettoyée du LLM
        old_code     : code original du fichier
        instructions : instructions envoyées au LLM (keyword scan)

    Returns:
        True si `code` ressemble à un fragment.
    """
    if not code or not old_code:
        return False

    # Une instruction de réduction justifie un fichier plus court
    if _is_reduction_instruction(instructions):
        return False

    # Seul critère conservé : longueur anormalement faible
    if len(old_code) > 100 and len(code) < len(old_code) * 0.5:
        return True

    return False


# Mots-clés qui signalent une opération légitimement réductrice
_REDUCTION_KEYWORDS: tuple[str, ...] = (
    "remove",
    "delete",
    "extract",
    "suppress",
    "retire",
    "retirer",
    "supprime",
    "supprimer",
    "extrai",
    "extrait",
    "extraire",
    "enlève",
    "enlever",
    "élague",
)


def _is_reduction_instruction(instructions: str) -> bool:
    """True si l'instruction demande de réduire le code."""
    if not instructions:
        return False
    lowered = instructions.lower()
    return any(kw in lowered for kw in _REDUCTION_KEYWORDS)

def _remove_tokens(code: str) -> str:
    """Retire les tokens de transport."""
    for token in INVALID_TOKENS:
        code = code.replace(token, "")
    return code


def _normalize_newlines(code: str) -> str:
    """Normalise les fins de ligne en LF."""
    return code.replace("\r\n", "\n").replace("\r", "\n")


def _remove_prompt_lines(lines: list[str]) -> list[str]:
    """
    Retire les lignes de prompt (marqueurs) mais CONSERVE les fences
    pour l'extraction ultérieure.
    """
    cleaned: list[str] = []
    skip_next = False

    for line in lines:
        stripped = line.strip()

        if any(marker in stripped for marker in PROMPT_MARKERS):
            skip_next = True
            continue

        if skip_next:
            skip_next = False
            continue

        cleaned.append(line)

    return cleaned


def _extract_code_from_fences(text: str) -> str | None:
    """
    Extrait le contenu entre la première et la dernière fence markdown.

    Gère les cas :
        fence + python + code + fence
        fence + code + fence

    Returns:
        Contenu entre les fences (sans les fences), ou None si pas
        de fences trouvées.
    """
    lines = text.splitlines(keepends=True)

    fence_indices = [
        i for i, line in enumerate(lines)
        if line.strip().startswith(CODE_FENCE)
    ]

    if len(fence_indices) < 2:
        return None

    start = fence_indices[0] + 1
    end = fence_indices[-1]

    if start >= end:
        return None

    return "".join(lines[start:end])


def _strip_trailing_explanations(code: str) -> str:
    """
    Retire les explications qui suivent le code.

    Stratégie :
        - On garde les lignes vides, commentaires, indentation.
        - On garde les lignes qui commencent par def, class, import, from, async def.
        - On s'arrête dès qu'on rencontre une ligne qui n'est rien de tout ça.
    """
    lines = code.splitlines()
    result: list[str] = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            result.append(line)
            continue

        if stripped.startswith("#"):
            result.append(line)
            continue

        if line.startswith((" ", "\t")):
            result.append(line)
            continue

        if stripped.startswith(("def ", "class ", "import ", "from ", "async def ")):
            result.append(line)
            continue

        break

    return "\n".join(result)


def _is_valid_python(code: str) -> bool:
    """Vérifie que le code est du Python syntaxiquement valide."""
    if not code.strip():
        return False
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def _keep_from_first_def(code: str) -> str:
    """
    Fallback historique : ne garde que la portion à partir du premier 'def '.

    Conservé pour les LLM qui ne mettent ni fences ni code propre.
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

    Stratégie (par ordre de préférence) :
        1. Extraire le contenu des fences markdown.
           Si le contenu est du Python valide, le retourner.
        2. Si pas de fences, essayer le code brut.
           Si valide, le retourner.
        3. Fallback : troncature à partir du premier 'def '.
        4. Si tout échoue : fallback par split sur 'def '.
    """
    if not isinstance(text, str):
        return ""

    code = _normalize_newlines(text)
    if not code:
        return ""

    code = _remove_tokens(code)

    extracted = _extract_code_from_fences(code)

    if extracted is not None:
        cleaned = _strip_trailing_explanations(extracted)

        lines = cleaned.splitlines(keepends=True)
        lines = _remove_prompt_lines(lines)
        cleaned = "".join(lines)

        if _is_valid_python(cleaned):
            return cleaned

        code = cleaned
    else:
        lines = code.splitlines(keepends=True)
        lines = _remove_prompt_lines(lines)
        code = "".join(lines)

        code = _strip_trailing_explanations(code)

        if _is_valid_python(code):
            return code

    fallback = _keep_from_first_def(code)

    if fallback.strip() and _is_valid_python(fallback):
        return fallback

    if not fallback.strip():
        fallback = _fallback_from_def_split(text)

    return fallback
