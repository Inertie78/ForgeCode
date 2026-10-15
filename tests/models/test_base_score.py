# tests/models/test_base_score.py

from forgecode.models.selection.scoring.base_score import BaseScore


def test_base_score_simple():
    hw = {"has_gpu": False}
    base = BaseScore(hw)

    entry = {
        "tier": "core",
        "backend": "llama_cpp",
        "config": type("C", (), {"extra": {"size_gb": 5}})(),
        "last_used": None,
    }

    score = base.compute(entry)
    assert score > 0
