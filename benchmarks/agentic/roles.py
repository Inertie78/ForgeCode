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

from benchmarks.agentic.protocols import LLMProtocol
from models.core import (
    CompletionRequest,
    LLMConfig,
)


# ---------------------------------------------------------------------------
# PROMPTS
# ---------------------------------------------------------------------------

# Simplifiés volontairement (cf. prompts/autonomous/*.md pour la prod)

PLANNER_SYSTEM_PROMPT = (
    "Tu es un planner. À partir d'une tâche, tu produis un plan "
    "d'action numéroté, concis, en français. Tu n'écris PAS de code. "
    "Tu ne produis AUCUN texte hors du plan."
)

CODER_SYSTEM_PROMPT = (
    "Tu es un coder. À partir d'un plan, tu écris UNIQUEMENT du code "
    "Python valide, sans markdown, sans explication, sans le mot "
    "'python' en début de réponse. Le code doit être auto-suffisant "
    "(stdlib uniquement). Tu ne produis AUCUN texte hors du code."
)

TESTER_SYSTEM_PROMPT = (
    "Tu es un tester. À partir d'un code Python, tu écris UNIQUEMENT "
    "des tests pytest valides, sans markdown, sans explication, sans "
    "le mot 'python' en début de réponse. Suppose que le code testé "
    "est importable depuis le module 'solution' "
    "(from solution import <nom_fonction>). Tu ne produis AUCUN texte "
    "hors des tests."
)

DEBUGGER_SYSTEM_PROMPT = (
    "Tu es un debugger. À partir d'un code Python, de tests pytest, et "
    "d'une erreur, tu renvoies UNIQUEMENT le code Python corrigé.\n\n"
    "RÈGLES ABSOLUES :\n"
    "- Tu ne modifies JAMAIS les tests.\n"
    "- Tu ne produis QUE le code Python corrigé.\n"
    "- Pas de markdown, pas du mot 'python', pas d'explication.\n\n"
    "Si le problème est dans les tests, adapte le code pour satisfaire "
    "les tests tels quels."
)

REVIEWER_SYSTEM_PROMPT = (
    "Tu es un reviewer. À partir d'un code Python, tu réponds "
    "EXACTEMENT au format JSON : "
    '{"verdict": "ok"|"ko", "comment": "<court>"}. '
    "Tu ne produis AUCUN texte hors du JSON."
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
        max_tokens=1024,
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
        max_tokens=1024,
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
        max_tokens=1024,
    )
    response = await llm.complete(request)
    return response.text


async def run_reviewer(llm: LLMProtocol, code: str) -> dict[str, str]:
    """
    Demande une revue au LLM et parse le JSON de verdict.

    Args:
        llm  : backend LLM
        code : code Python à reviewer

    Returns:
        Un dict {"verdict": "ok"|"ko", "comment": str}.
        En cas de JSON invalide ou de forme inattendue, retourne
        {"verdict": "ko", "comment": "<raison>"}.
    """
    user = f"Code :\n{code}\n\nJSON :"
    request = _make_request(
        model_name=llm.config.model_name,
        system_prompt=REVIEWER_SYSTEM_PROMPT,
        user_content=user,
        max_tokens=256,
    )

    response = await llm.complete(request)
    raw = response.text.strip()

    # Tolérance : certains modèles enrobent le JSON dans ```json ... ```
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
    "PLANNER_SYSTEM_PROMPT",
    "CODER_SYSTEM_PROMPT",
    "TESTER_SYSTEM_PROMPT",
    "DEBUGGER_SYSTEM_PROMPT",
    "REVIEWER_SYSTEM_PROMPT",
]
