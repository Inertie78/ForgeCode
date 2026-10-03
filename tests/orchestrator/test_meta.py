# tests/agents/orchestrator/test_orchestrator_meta.py

from __future__ import annotations

from forgecode.agents.orchestrator.meta import (
    default_meta,
    normalize_meta,
)


# ---------------------------------------------------------------------------
# default_meta
# ---------------------------------------------------------------------------


def test_default_meta_has_all_keys():
    meta = default_meta()

    assert meta["rollback"] is False
    assert meta["errors_detected"] == 0
    assert meta["debugger_fix_applied"] is False
    assert meta["retry_count"] == 0
    assert meta["timeline"] == []


def test_default_meta_returns_new_dict():
    m1 = default_meta()
    m2 = default_meta()

    m1["rollback"] = True
    assert m2["rollback"] is False


# ---------------------------------------------------------------------------
# normalize_meta — cas invalides
# ---------------------------------------------------------------------------


def test_normalize_meta_none():
    assert normalize_meta(None) == default_meta()


def test_normalize_meta_string():
    assert normalize_meta("not a dict") == default_meta()


def test_normalize_meta_list():
    assert normalize_meta([1, 2, 3]) == default_meta()


# ---------------------------------------------------------------------------
# normalize_meta — cas valides
# ---------------------------------------------------------------------------


def test_normalize_meta_empty_dict():
    assert normalize_meta({}) == default_meta()


def test_normalize_meta_partial():
    result = normalize_meta({"rollback": True})

    assert result["rollback"] is True
    assert result["errors_detected"] == 0
    assert result["retry_count"] == 0


def test_normalize_meta_casts_types():
    result = normalize_meta({
        "errors_detected": "5",
        "retry_count": "3",
    })

    assert result["errors_detected"] == 5
    assert result["retry_count"] == 3


def test_normalize_meta_handles_invalid_int():
    result = normalize_meta({
        "errors_detected": "not a number",
        "retry_count": "also not a number",
    })

    assert result["errors_detected"] == 0
    assert result["retry_count"] == 0


def test_normalize_meta_casts_bool():
    result = normalize_meta({
        "rollback": 1,
        "debugger_fix_applied": 0,
    })

    assert result["rollback"] is True
    assert result["debugger_fix_applied"] is False


def test_normalize_meta_fixes_timeline_type():
    result = normalize_meta({"timeline": "not a list"})
    assert result["timeline"] == []


def test_normalize_meta_keeps_existing_timeline():
    timeline = ["step1", "step2"]
    result = normalize_meta({"timeline": timeline})
    assert result["timeline"] == timeline
