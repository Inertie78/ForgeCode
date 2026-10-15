# tests/agents/orchestrator/test_run_controlled_no_deadlock.py
"""Tests anti-régression pour run_controlled (deadlock asyncio.Semaphore)."""

from __future__ import annotations

import asyncio

import pytest

import logging

@pytest.fixture
def orchestrator_with_semaphore():
    """
    Orchestrateur minimal pour tester run_controlled en isolation.

    On construit une instance via __new__ (pas __init__) car __init__
    déclenche StartupValidator, charge les composants, etc. On fournit
    manuellement les attributs requis par run_controlled.
    """
    from forgecode.agents.orchestrator.base import AgentOrchestrator

    orch = AgentOrchestrator.__new__(AgentOrchestrator)

    # Attributs requis par run_controlled
    orch.parallel_semaphore = asyncio.Semaphore(1)
    orch._semaphore_owner = None

    # Logger : on utilise setattr pour éviter les warnings de typage
    # statique (l'attribut existe bien à l'exécution).
    setattr(orch, "logger", logging.getLogger("test.orch"))

    return orch

@pytest.mark.asyncio
async def test_run_controlled_simple(orchestrator_with_semaphore):
    """Cas nominal : une coroutine, pas de réentrance."""
    orch = orchestrator_with_semaphore

    async def simple():
        return "ok"

    result = await asyncio.wait_for(
        orch.run_controlled(simple()),
        timeout=1.0,
    )
    assert result == "ok"
    assert orch._semaphore_owner is None  # libéré


@pytest.mark.asyncio
async def test_run_controlled_none_is_noop(orchestrator_with_semaphore):
    """run_controlled(None) retourne None sans toucher au sémaphore."""
    orch = orchestrator_with_semaphore

    result = await asyncio.wait_for(
        orch.run_controlled(None),
        timeout=1.0,
    )
    assert result is None
    assert orch._semaphore_owner is None


@pytest.mark.asyncio
async def test_run_controlled_reentrance_does_not_deadlock(
    orchestrator_with_semaphore,
):
    """
    Régression : run_controlled ne doit PAS deadlocker
    en cas de réentrance (même tâche, sémaphore déjà tenu).
    """
    orch = orchestrator_with_semaphore

    async def nested():
        return await orch.run_controlled(
            asyncio.sleep(0, result="nested-ok")
        )

    async def outer():
        return await orch.run_controlled(nested())

    result = await asyncio.wait_for(outer(), timeout=1.0)
    assert result == "nested-ok"


@pytest.mark.asyncio
async def test_run_controlled_sequential_reacquire(
    orchestrator_with_semaphore,
):
    """Après une réentrance détectée, le sémaphore reste utilisable."""
    orch = orchestrator_with_semaphore

    async def reentrant():
        return await orch.run_controlled(
            asyncio.sleep(0, result="inner")
        )

    # 1er appel (acquiert le sémaphore, détecte la réentrance interne)
    await asyncio.wait_for(
        orch.run_controlled(reentrant()),
        timeout=1.0,
    )

    # 2e appel séquentiel (doit réacquérir proprement)
    async def simple():
        return "second"

    result = await asyncio.wait_for(
        orch.run_controlled(simple()),
        timeout=1.0,
    )
    assert result == "second"


@pytest.mark.asyncio
async def test_run_controlled_releases_on_exception(
    orchestrator_with_semaphore,
):
    """Le sémaphore doit être libéré même si la coroutine lève."""
    orch = orchestrator_with_semaphore

    async def boom():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        await asyncio.wait_for(
            orch.run_controlled(boom()),
            timeout=1.0,
        )

    # Le sémaphore doit être libéré
    assert orch._semaphore_owner is None

    # Et réutilisable
    async def simple():
        return "after-exception"

    result = await asyncio.wait_for(
        orch.run_controlled(simple()),
        timeout=1.0,
    )
    assert result == "after-exception"
