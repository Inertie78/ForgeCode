# tests/memory/test_plan_record.py

"""Tests unitaires pour PlanRecord et sa (dé)sérialisation.

Couvre D30 (Literal), D34 (timestamp ISO), D35 (record_id
déterministe), D38 (files_touched), D41 (corruption → erreur
explicite).
"""

from __future__ import annotations

from typing import cast

import copy

import pytest

from forgecode.memory.plan_record import (
    Outcome,
    PlanRecord,
    PlanRecordError,
    deserialize_plan_record,
    now_utc_iso,
    serialize_plan_record,
)
from forgecode.core.planning.plan import Plan, PlanStep


# ----------------------------------------------------------------------
# FIXTURES
# ----------------------------------------------------------------------


def _make_plan() -> Plan:
    return Plan(
        objective="add a test for foo",
        steps=(
            PlanStep(
                id=1,
                description="write test",
                files=("tests/test_foo.py",),
                symbols=("test_foo",),
                success_criteria="pytest passes",
            ),
        ),
        is_complete=True,
        rationale="trivial",
    )


def _make_record(
    objective: str = "add a test for foo",
    plan: Plan | None = None,
    files_touched: tuple[str, ...] = ("tests/test_foo.py",),
    outcome: Outcome = "success",
    project_fingerprint: str = "a1b2c3d4e5f60718",
    timestamp: str = "2026-11-28T12:00:00+00:00",
    failure_reason: str = "",
) -> PlanRecord:
    return PlanRecord(
        objective=objective,
        plan=plan if plan is not None else _make_plan(),
        files_touched=files_touched,
        outcome=outcome,
        project_fingerprint=project_fingerprint,
        timestamp=timestamp,
        failure_reason=failure_reason,
    )


# ----------------------------------------------------------------------
# CONSTRUCTION
# ----------------------------------------------------------------------


def test_plan_record_valid_construction() -> None:
    record = _make_record()
    assert record.objective == "add a test for foo"
    assert record.outcome == "success"
    assert record.failure_reason == ""


def test_plan_record_rejects_empty_objective() -> None:
    with pytest.raises(PlanRecordError, match="objective"):
        _make_record(objective="")


def test_plan_record_rejects_invalid_outcome() -> None:
    with pytest.raises(PlanRecordError, match="outcome"):
        _make_record(outcome=cast(Outcome, "sucess"))


def test_plan_record_rejects_failure_without_reason() -> None:
    with pytest.raises(PlanRecordError, match="failure_reason"):
        _make_record(outcome="failure", failure_reason="")


def test_plan_record_rejects_success_with_reason() -> None:
    with pytest.raises(PlanRecordError, match="failure_reason"):
        _make_record(outcome="success", failure_reason="oops")


def test_plan_record_rejects_empty_fingerprint() -> None:
    with pytest.raises(PlanRecordError, match="project_fingerprint"):
        _make_record(project_fingerprint="")


# ----------------------------------------------------------------------
# RECORD ID (D35)
# ----------------------------------------------------------------------


def test_record_id_is_deterministic() -> None:
    assert _make_record().record_id == _make_record().record_id


def test_record_id_changes_with_timestamp() -> None:
    a = _make_record(timestamp="2026-11-28T12:00:00+00:00")
    b = _make_record(timestamp="2026-11-28T12:00:01+00:00")
    assert a.record_id != b.record_id


def test_record_id_changes_with_fingerprint() -> None:
    a = _make_record(project_fingerprint="a" * 16)
    b = _make_record(project_fingerprint="b" * 16)
    assert a.record_id != b.record_id


def test_record_id_changes_with_objective() -> None:
    a = _make_record(objective="add a test for foo")
    b = _make_record(objective="add a test for bar")
    assert a.record_id != b.record_id


def test_record_id_length() -> None:
    assert len(_make_record().record_id) == 16


# ----------------------------------------------------------------------
# SÉRIALISATION (D38)
# ----------------------------------------------------------------------


def test_serialize_deserialize_roundtrip() -> None:
    record = _make_record()
    data = serialize_plan_record(record)
    restored = deserialize_plan_record(record.record_id, data)
    assert restored == record


def test_serialize_roundtrip_failure() -> None:
    record = _make_record(
        outcome="failure", failure_reason="tests failed"
    )
    data = serialize_plan_record(record)
    restored = deserialize_plan_record(record.record_id, data)
    assert restored.outcome == "failure"
    assert restored.failure_reason == "tests failed"


def test_serialize_outputs_json_compatible_dict() -> None:
    import json

    data = serialize_plan_record(_make_record())
    # Ne lève pas
    json.dumps(data)
    assert isinstance(data["files_touched"], list)


def test_deserialize_wraps_plan_error() -> None:
    """Une donnée corrompue lève PlanRecordError (D41)."""
    record = _make_record()
    data = copy.deepcopy(serialize_plan_record(record))
    data["plan"] = {"objective": "x"}  # plan incomplet
    with pytest.raises(PlanRecordError, match="corrupted"):
        deserialize_plan_record(record.record_id, data)


def test_deserialize_rejects_non_list_files_touched() -> None:
    record = _make_record()
    data = copy.deepcopy(serialize_plan_record(record))
    data["files_touched"] = "not-a-list"
    with pytest.raises(PlanRecordError, match="files_touched"):
        deserialize_plan_record(record.record_id, data)


# ----------------------------------------------------------------------
# TIMESTAMP (D34)
# ----------------------------------------------------------------------


def test_now_utc_iso_is_iso8601_utc() -> None:
    ts = now_utc_iso()
    assert "+00:00" in ts
    # Triable lexicographiquement (propriété voulue, D34)
    assert ts > "2020-01-01T00:00:00+00:00"
