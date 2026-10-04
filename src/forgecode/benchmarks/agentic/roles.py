# benchmarks/agentic/roles.py

"""
Rôles agentiques pour le benchmark agentique (mode LLM direct).

Chaque rôle = une fonction pure qui appelle llm.complete() avec un
prompt spécialisé. Pas de dépendance aux agents de prod ni à
l'orchestrateur.

Responsabilités :
    - construire les CompletionRequest pour chaque rôle
    - parser la sortie du reviewer (JSON strict)
    - rester testable sans GPU (via un faux LLM)

Ne fait pas :
    - l'orchestration du workflow (voir workflow_llm.py)
    - l'exécution du code généré (voir sandbox.py)
    - le scoring (voir scorer.py)

Design :
    - une fonction par rôle : run_planner, run_coder, run_tester,
      run_debugger, run_reviewer
    - prompts simplifiés (≠ prompts/autonomous/*.md de la prod)
    - le reviewer retourne un dict {verdict, comment}
    - tous les autres retournent str
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.benchmarks.agentic.protocols import LLMProtocol
from forgecode.models.core import (
    CompletionRequest,
    LLMConfig,
)


# ---------------------------------------------------------------------------
# PROMPTS
# ---------------------------------------------------------------------------

PLANNER_SYSTEM_PROMPT = (
    "Tu es un planner. À partir d'une tâche, tu produis un plan "
    "d'action numéroté, concis, en français. Tu n'écris PAS de code. "
    "Tu ne produis AUCUN texte hors du plan."
)

CODER_SYSTEM_PROMPT = (
    "Tu es un coder Python. À partir d'un plan, tu écris UNIQUEMENT "
    "du code Python valide.\n\n"
    "RÈGLES ABSOLUES :\n"
    "- Réponds UNIQUEMENT par du code Python.\n"
    "- AUCUN texte, AUCUNE explication, AUCUN markdown.\n"
    "- N'écris JAMAIS 'python' ni ``` en début de réponse.\n"
    "- Commence DIRECTEMENT par `def`, `import`, `class` ou `from`.\n"
    "- Pas de `print()` à la fin du fichier.\n"
    "- Pas de `if __name__ == \"__main__\":`.\n"
    "- Utilise des type hints et une docstring courte quand c'est "
    "naturel.\n"
    "- Si la tâche demande une classe, écris une classe ; si elle "
    "demande une fonction, écris une fonction."
)

TESTER_SYSTEM_PROMPT = (
    "Tu es un tester Python. À partir d'un code Python, tu écris "
    "UNIQUEMENT des tests pytest valides.\n\n"
    "RÈGLES ABSOLUES :\n"
    "- Réponds UNIQUEMENT par du code Python de tests.\n"
    "- AUCUN texte, AUCUNE explication, AUCUN markdown.\n"
    "- Commence DIRECTEMENT par `from solution import <nom>`.\n"
    "- Utilise le nom EXACT de la fonction/classe définie dans le "
    "code.\n"
    "- Chaque test appelle la fonction avec des arguments CONCRETS.\n"
    "- Teste UNIQUEMENT des cas ÉVIDENTS et documentés.\n"
    "- N'INVENTE PAS de cas limites : pas de nombres négatifs, pas "
    "de types invalides (float, str), pas de ValueError, pas de "
    "TypeError, pas de pytest.raises.\n"
    "- Pour une classe, instancie-la avec des arguments valides.\n"
    "- Maximum 5 tests, tous avec des entrées valides.\n"
    "- Format de nom : test_<description>."
)

TESTER_FIX_SYSTEM_PROMPT = (
    "Tu es un tester correcteur Python. À partir d'un code Python, "
    "de tests pytest actuels et de l'erreur observée, tu renvoies "
    "UNIQUEMENT un nouveau jeu de tests pytest valides.\n\n"
    "MÉTHODE OBLIGATOIRE (dans cet ordre) :\n"
    "1. LIS le code attentivement, ligne par ligne.\n"
    "2. POUR CHAQUE test qui échoue, EXÉCUTE MENTALEMENT le code "
    "avec les arguments du test.\n"
    "3. ÉCRIS l'assertion avec la valeur EXACTE que tu as calculée.\n"
    "4. Ne JAMAIS écrire une valeur 'au hasard', 'environ', ou "
    "'à peu près'.\n\n"
    "RÈGLES ABSOLUES :\n"
    "- Réponds UNIQUEMENT par du code Python de tests.\n"
    "- AUCUN texte explicatif, AUCUNE phrase, AUCUN markdown.\n"
    "- Commence DIRECTEMENT par `from solution import ...`.\n"
    "- Importe le nom EXACT de la fonction/classe définie dans le "
    "code.\n"
    "- Si les tests actuels échouent parce que les valeurs attendues "
    "sont FAUSSES, RECALCULE-les à partir du code.\n"
    "- Si les tests testent des cas qui N'EXISTENT PAS dans le code "
    "(fonction absente, paramètre inexistant), SUPPRIME-les.\n"
    "- N'INVENTE PAS de cas limites (nombres négatifs, types "
    "invalides, ValueError, TypeError, pytest.raises).\n"
    "- Maximum 5 tests, tous avec des entrées valides.\n\n"
    "EXEMPLE :\n"
    "Code :\n"
    "    def fibonacci(n: int) -> int:\n"
    "        if n <= 1:\n"
    "            return n\n"
    "        return fibonacci(n - 1) + fibonacci(n - 2)\n\n"
    "Tests actuels (faux) :\n"
    "    from solution import fibonacci\n\n"
    "    def test_fib_10():\n"
    "        assert fibonacci(10) == 999  # ← valeur inventée\n\n"
    "Erreur : AssertionError: assert 55 == 999\n\n"
    "Nouveaux tests (corrects) :\n"
    "    from solution import fibonacci\n\n"
    "    def test_fib_0():\n"
    "        assert fibonacci(0) == 0\n\n"
    "    def test_fib_1():\n"
    "        assert fibonacci(1) == 1\n\n"
    "    def test_fib_10():\n"
    "        assert fibonacci(10) == 55  # ← valeur calculée"
)

DEBUGGER_SYSTEM_PROMPT = (
    "Tu es un debugger Python. À partir d'un code Python, de tests "
    "pytest et d'une erreur, tu renvoies UNIQUEMENT le code Python "
    "corrigé.\n\n"
    "RÈGLES ABSOLUES :\n"
    "- Réponds UNIQUEMENT par du code Python.\n"
    "- AUCUN texte, AUCUNE explication, AUCUN markdown.\n"
    "- N'écris JAMAIS 'python' ni ``` en début de réponse.\n"
    "- Commence DIRECTEMENT par `def`, `import`, `class` ou `from`.\n"
    "- Tu ne modifies JAMAIS les tests.\n"
    "- Si l'erreur est une NameError, un ImportError ou une "
    "SyntaxError, le problème est probablement dans le code : "
    "corrige-le.\n"
    "- Si l'erreur est une AssertionError (les tests échouent), "
    "vérifie si le code respecte bien l'intention des tests.\n"
    "- Si tu n'es pas sûr, retourne le code tel quel (sans "
    "modification)."
)

REVIEWER_SYSTEM_PROMPT = (
    "Tu es un reviewer. Tu reçois un code Python, ses tests pytest, "
    "et les résultats d'exécution de DEUX suites de tests :\n"
    "- tests LLM : générés par le LLM\n"
    "- tests externes : vérité terrain fournie par le benchmark\n\n"
    "Réponds EXACTEMENT au format JSON : "
    '{"verdict": "ok"|"ko", "comment": "<court>"}\n\n'
    "RÈGLES ABSOLUES (par ordre de priorité) :\n"
    "- Si les tests EXTERNES PASSENT → 'ok' (vérité terrain validée).\n"
    "- Si les tests EXTERNES ÉCHOUENT → 'ko' (le code ne satisfait "
    "pas le comportement attendu).\n"
    "- Si les tests externes ne sont pas disponibles :\n"
    "  - Si les tests LLM PASSENT → 'ok'.\n"
    "  - Si les tests LLM ÉCHOUENT → 'ko'.\n"
    "- Tu NE juges PAS la performance, l'élégance, la complexité.\n"
    "- Tu ne te bases PAS sur d'éventuels échecs passés : seul "
    "l'état FINAL compte.\n"
    "- En cas de doute, tu dis 'ok' (le code a déjà passé les tests).\n\n"
    "Exemples :\n"
    '- Tests externes PASSED → {"verdict": "ok", "comment": "external ok"}\n'
    '- Tests externes FAILED → {"verdict": "ko", "comment": "external ko"}\n'
    '- Pas de tests externes, LLM PASSED → {"verdict": "ok", "comment": "llm ok"}\n'
    '- Pas de tests externes, LLM FAILED → {"verdict": "ko", "comment": "llm ko"}'
)

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _make_request(
    model_name: str,
    system_prompt: str,
    user_content: str,
    max_tokens: int = 1024,
    temperature: float = 0.0,
) -> CompletionRequest:
    """Construit un CompletionRequest minimal pour un rôle."""
    config = LLMConfig(
        model_name=model_name,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return CompletionRequest(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": user_content}],
        config=config,
    )


# ---------------------------------------------------------------------------
# RÔLES
# ---------------------------------------------------------------------------

def _looks_like_python_code(text: str) -> bool:
    """
    Détecte si un texte ressemble à du code Python exécutable.

    Utilisé comme garde-fou : si le LLM retourne du blabla au lieu
    de code, on peut retenter ou fallback.

    Heuristique :
        - au moins une ligne commence par def/import/class/from
        - OU au moins 3 lignes non vides
        - ET le texte ne contient pas trop de phrases en français
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False

    code_starts = ("def ", "import ", "class ", "from ", "@", "#")
    has_code_start = any(
        line.startswith(code_starts) for line in lines
    )
    if not has_code_start:
        return False

    # Rejet : trop de lignes qui ressemblent à des phrases
    french_words = (
        "le ", "la ", "les ", "un ", "une ", "des ",
        "il ", "elle ", "nous ", "vous ", "ils ",
        "pour ", "que ", "qui ", "est ", "sont ",
    )
    prose_lines = 0
    for line in lines:
        lower = line.lower()
        if any(lower.startswith(w) for w in french_words):
            prose_lines += 1

    # Si plus de 30% de lignes ressemblent à de la prose, ce n'est
    # probablement pas du code.
    return prose_lines / len(lines) < 0.3

async def run_planner(
    llm: LLMProtocol,
    task: str,
    initial_code: str = "",
) -> str:
    """
    Demande un plan au LLM.

    Args:
        llm          : backend LLM
        task         : description textuelle de la tâche
        initial_code : code existant à corriger (optionnel)

    Returns:
        Le plan brut renvoyé par le LLM (str).
    """
    if initial_code:
        user = (
            f"Tâche :\n{task}\n\n"
            f"Code existant à corriger :\n{initial_code}\n\n"
            f"Plan de correction :"
        )
    else:
        user = f"Tâche :\n{task}\n\nPlan :"

    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=PLANNER_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=512,
    )
    response = await llm.complete(request)
    return response.text


async def run_coder(
    llm: LLMProtocol,
    plan: str,
    initial_code: str = "",
) -> str:
    """
    Demande du code au LLM à partir d'un plan.

    Args:
        llm          : backend LLM
        plan         : plan produit par run_planner
        initial_code : code existant à modifier (optionnel)

    Returns:
        Le code Python brut (str).
    """
    if initial_code:
        user = (
            f"Code existant :\n{initial_code}\n\n"
            f"Plan de correction :\n{plan}\n\n"
            f"Code corrigé :"
        )
    else:
        user = f"Plan :\n{plan}\n\nCode :"

    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=CODER_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=1536,
    )
    response = await llm.complete(request)
    return response.text

async def run_tester(llm: LLMProtocol, code: str) -> str:
    """
    Demande des tests pytest au LLM à partir d'un code.

    Args:
        llm  : backend LLM
        code : code Python à tester

    Returns:
        Les tests pytest bruts (str).
    """
    user = f"Code :\n{code}\n\nTests :"
    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=TESTER_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=1536,   # ← augmenté (avant 1024)
    )
    response = await llm.complete(request)
    return response.text

async def run_tester_fix(
    llm: LLMProtocol,
    code: str,
    tests: str,
    error: str,
) -> str:
    """
    Corrige les tests pytest à partir d'un échec observé.

    Étape dédiée : si la sandbox échoue alors que le code semble bon,
    c'est probablement les tests qui sont en cause. Le tester_fix
    re-génère des tests valides (contrairement au debugger qui ne
    touche qu'au code).

    Args:
        llm   : backend LLM
        code  : code Python (référence pour les noms de fonctions)
        tests : tests pytest actuels (à corriger)
        error : erreur observée (traceback ou assertion)

    Returns:
        Nouveaux tests pytest (str).
    """
    user = (
        f"Code :\n{code}\n\n"
        f"Tests actuels :\n{tests}\n\n"
        f"Erreur observée :\n{error}\n\n"
        f"Nouveaux tests :"
    )
    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=TESTER_FIX_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=1536,   # ← augmenté
    )
    response = await llm.complete(request)
    return response.text


async def run_debugger(
    llm: LLMProtocol,
    code: str,
    tests: str,
    error: str,
) -> str:
    """
    Demande une correction au LLM à partir d'un code et d'une erreur.

    Le debugger VOIT les tests mais ne peut PAS les modifier : il ne
    retourne que du code. C'est volontaire (anti-triche : pas de
    suppression de tests pour faire passer le workflow).

    Args:
        llm   : backend LLM
        code  : code Python qui échoue
        tests : tests pytest (lecture seule)
        error : message d'erreur (traceback ou assertion)

    Returns:
        Le code corrigé brut (str). Les tests ne sont jamais renvoyés.
    """
    user = (
        f"Code :\n{code}\n\n"
        f"Tests :\n{tests}\n\n"
        f"Erreur :\n{error}\n\n"
        f"Code corrigé :"
    )
    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=DEBUGGER_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=1536,
    )
    response = await llm.complete(request)
    return response.text


async def run_reviewer(
    llm: LLMProtocol,
    code: str,
    tests: str,
    sandbox_passed: bool,
    external_passed: bool | None = None,
) -> dict[str, str]:
    """
    Demande une revue au LLM (code + tests + résultats sandbox).

    Le reviewer reçoit DEUX informations :
        - sandbox_passed   : tests LLM (générés)
        - external_passed  : tests externes (vérité terrain), optionnel

    Le reviewer juge l'état FINAL, pas l'historique.

    Args:
        llm             : backend LLM
        code            : code Python à reviewer
        tests           : tests pytest associés
        sandbox_passed  : True si les tests LLM passent
        external_passed : True si les tests externes passent,
                          None si pas de tests externes

    Returns:
        Un dict {"verdict": "ok"|"ko", "comment": str}.
    """
    # Formatage du contexte pour le LLM
    llm_status = "PASSED" if sandbox_passed else "FAILED"

    if external_passed is None:
        external_status = "N/A (pas de tests externes)"
    else:
        external_status = "PASSED" if external_passed else "FAILED"

    user = (
        f"Code :\n{code}\n\n"
        f"Tests LLM :\n{tests}\n\n"
        f"Résultat tests LLM : {llm_status}\n"
        f"Résultat tests externes : {external_status}\n\n"
        f"JSON :"
    )

    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=REVIEWER_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=256,
    )

    response = await llm.complete(request)
    raw = response.text.strip()

    # Tolérance markdown
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        data: Any = json.loads(raw)
    except json.JSONDecodeError:
        return {"verdict": "ko", "comment": f"JSON invalide: {raw[:80]!r}"}

    if not isinstance(data, dict):
        return {"verdict": "ko", "comment": "JSON non-objet"}

    verdict = str(data.get("verdict", "ko")).lower()
    if verdict not in ("ok", "ko"):
        verdict = "ko"

    return {
        "verdict": verdict,
        "comment": str(data.get("comment", ""))[:200],
    }

__all__ = [
    "run_planner",
    "run_coder",
    "run_tester",
    "run_debugger",
    "run_reviewer",
    "run_tester_fix",
    "PLANNER_SYSTEM_PROMPT",
    "CODER_SYSTEM_PROMPT",
    "TESTER_SYSTEM_PROMPT",
    "DEBUGGER_SYSTEM_PROMPT",
    "REVIEWER_SYSTEM_PROMPT",
    "TESTER_FIX_SYSTEM_PROMPT",
]
