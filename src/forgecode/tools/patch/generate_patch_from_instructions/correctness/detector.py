# tools/patch/generate_patch_from_instructions/correctness/detector.py

from __future__ import annotations

from .docstring_check import check_docstring
from .edge_case_check import check_edge_cases
from .robustness_check import check_robustness
from .syntax_check import check_fix_errors, is_valid_python


# Ordre important : on teste du plus spécifique au plus général
_CHECKERS = (
    check_fix_errors,
    check_docstring,
    check_edge_cases,
    check_robustness,
)


def is_code_already_correct(
    code: str | None,
    instructions: str | None,
) -> bool:
    """
    Détermine si le code existant est déjà correct par rapport aux
    instructions.

    Retourne False si :
        - le code ou les instructions sont vides/invalides
        - le code n'est pas syntaxiquement valide
        - aucun checker ne détecte que le code est correct

    Retourne True si un checker détecte que le code est déjà correct.
    """
    if not code or not isinstance(code, str):
        return False

    if not instructions or not isinstance(instructions, str):
        return False

    if not is_valid_python(code):
        return False

    instructions_lower = instructions.lower()

    for checker in _CHECKERS:
        result = checker(code, instructions_lower)
        if result is True:
            return True

    return False
