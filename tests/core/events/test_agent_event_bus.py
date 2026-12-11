# tests/core/events/test_agent_event_bus.py

"""Tests du bus unique AgentEventBus."""
from __future__ import annotations

import asyncio

import pytest

from forgecode.agents.orchestrator.events.bus import (
    AgentEvent,
    AgentEventBus,
    EventKind,
)
from forgecode.core.agent.autonomous_loop import Budget
from forgecode.core.events import (
    EvaluationCompleted,
    LoopEventType,
    LoopStarted,
)
from forgecode.core.events.typed import emit_typed


@pytest.mark.asyncio
async def test_emit_string_subscribe():
    """bus.emit + subscribe avec EventKind."""
    bus = AgentEventBus()
    received: list[AgentEvent] = []

    async def handler(event: AgentEvent) -> None:
        received.append(event)

    bus.subscribe(EventKind.TOOL_EXECUTED, handler)
    bus.start()
    try:
        await bus.emit(EventKind.TOOL_EXECUTED, {"tool": "write_file"})
        await asyncio.sleep(0.1)
    finally:
        await bus.stop()

    assert len(received) == 1
    assert received[0].kind is EventKind.TOOL_EXECUTED
    assert received[0].data["tool"] == "write_file"


@pytest.mark.asyncio
async def test_emit_string_subscribe_with_str():
    """bus.emit + subscribe acceptent aussi une string (rétrocompat)."""
    bus = AgentEventBus()
    received: list[AgentEvent] = []

    async def handler(event: AgentEvent) -> None:
        received.append(event)

    bus.subscribe("tool_executed", handler)
    bus.start()
    try:
        await bus.emit("tool_executed", {"tool": "read_file"})
        await asyncio.sleep(0.1)
    finally:
        await bus.stop()

    assert len(received) == 1
    assert received[0].kind.value == "tool_executed"
    assert received[0].data["tool"] == "read_file"


@pytest.mark.asyncio
async def test_emit_loop_typed_subscribe():
    """emit_typed + subscribe_loop (API typée)."""
    bus = AgentEventBus()
    received: list[dict] = []

    def handler(payload: dict) -> None:
        received.append(payload)

    bus.subscribe_loop(LoopEventType.LOOP_STARTED, handler)
    bus.start()
    try:
        await emit_typed(
            LoopStarted(objective="x", budget=Budget(1, 1, 1)),
            bus,
        )
        await asyncio.sleep(0.1)
    finally:
        await bus.stop()

    assert len(received) == 1
    assert received[0]["objective"] == "x"
    assert received[0]["budget"]["max_iterations"] == 1


@pytest.mark.asyncio
async def test_emit_loop_string_listener():
    """Un LoopEvent émis est visible par un listener string (EventKind)."""
    bus = AgentEventBus()
    received: list[AgentEvent] = []

    async def handler(event: AgentEvent) -> None:
        received.append(event)

    bus.subscribe(EventKind.LOOP_EVALUATION_COMPLETED, handler)
    bus.start()
    try:
        await emit_typed(
            EvaluationCompleted(satisfied=True, reason="ok", confidence=0.9),
            bus,
        )
        await asyncio.sleep(0.1)
    finally:
        await bus.stop()

    assert len(received) == 1
    assert received[0].kind is EventKind.LOOP_EVALUATION_COMPLETED
    assert received[0].data["satisfied"] is True
    assert received[0].data["confidence"] == 0.9
    assert received[0].agent == "AutonomousLoop"


@pytest.mark.asyncio
async def test_publish_nowait_to_legacy_listener():
    """publish_nowait(AgentEvent(...)) → listener string reçoit l'event."""
    bus = AgentEventBus()
    received: list[AgentEvent] = []

    def handler(event: AgentEvent) -> None:
        received.append(event)

    bus.subscribe(EventKind.PLAN_COMPLETED, handler)
    bus.start()
    try:
        bus.publish_nowait(
            AgentEvent(
                kind=EventKind.PLAN_COMPLETED,
                agent="Executor",
                data={"reason": "finish"},
            )
        )
        await asyncio.sleep(0.1)
    finally:
        await bus.stop()

    assert len(received) == 1
    assert received[0].kind is EventKind.PLAN_COMPLETED
    assert received[0].agent == "Executor"
    assert received[0].data == {"reason": "finish"}


@pytest.mark.asyncio
async def test_emit_typed_noop_when_bus_none():
    """emit_typed(None) est un no-op silencieux."""
    await emit_typed(
        LoopStarted(objective="x", budget=Budget(1, 1, 1)),
        None,
    )
