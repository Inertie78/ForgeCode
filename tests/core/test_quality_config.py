# tests/core/test_quality_config.py

"""Tests unitaires de QualityGateConfig."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from forgecode.core.quality_config import (
    QualityGateConfig,
    get_quality_config,
)


# ============================================================================
# DÉFAUTS
# ============================================================================


class TestDefaults:
    def test_all_defaults(self):
        cfg = QualityGateConfig()
        assert cfg.mode == "warn"
        assert cfg.pylint_min_score == 10.0
        assert cfg.xenon_max_rank == "B"
        assert cfg.require_tests_pass is True

    def test_enabled_true_by_default(self):
        assert QualityGateConfig().enabled is True

    def test_strict_false_by_default(self):
        assert QualityGateConfig().strict is False


# ============================================================================
# HELPERS (enabled / strict)
# ============================================================================


class TestHelpers:
    def test_off_not_enabled(self):
        cfg = QualityGateConfig(mode="off")
        assert cfg.enabled is False
        assert cfg.strict is False

    def test_warn_enabled_not_strict(self):
        cfg = QualityGateConfig(mode="warn")
        assert cfg.enabled is True
        assert cfg.strict is False

    def test_strict_enabled_and_strict(self):
        cfg = QualityGateConfig(mode="strict")
        assert cfg.enabled is True
        assert cfg.strict is True


# ============================================================================
# VALIDATION — mode
# ============================================================================


class TestModeValidation:
    def test_accepts_all_valid_modes(self):
        for mode in ("off", "warn", "strict"):
            cfg = QualityGateConfig(mode=mode)
            assert cfg.mode == mode

    def test_rejects_invalid_mode(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(mode="banana")  # type: ignore[arg-type]

    def test_rejects_empty_mode(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(mode="")  # type: ignore[arg-type]


# ============================================================================
# VALIDATION — pylint_min_score
# ============================================================================


class TestPylintScoreBounds:
    def test_accepts_zero(self):
        assert QualityGateConfig(pylint_min_score=0.0).pylint_min_score == 0.0

    def test_accepts_ten(self):
        assert QualityGateConfig(pylint_min_score=10.0).pylint_min_score == 10.0

    def test_accepts_middle(self):
        assert QualityGateConfig(pylint_min_score=8.5).pylint_min_score == 8.5

    def test_rejects_negative(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(pylint_min_score=-0.1)

    def test_rejects_above_ten(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(pylint_min_score=10.1)


# ============================================================================
# VALIDATION — xenon_max_rank
# ============================================================================


class TestXenonRankPattern:
    def test_accepts_all_ranks(self):
        for rank in "ABCDEF":
            cfg = QualityGateConfig(xenon_max_rank=rank)
            assert cfg.xenon_max_rank == rank

    def test_rejects_lowercase(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(xenon_max_rank="b")

    def test_rejects_two_letters(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(xenon_max_rank="BB")

    def test_rejects_out_of_range(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(xenon_max_rank="Z")

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            QualityGateConfig(xenon_max_rank="")


# ============================================================================
# ENV OVERRIDES
# ============================================================================


class TestEnvOverrides:
    def test_env_prefix_mode(self, monkeypatch):
        monkeypatch.setenv("FORGECODE_QUALITY_MODE", "strict")
        cfg = QualityGateConfig()
        assert cfg.mode == "strict"

    def test_env_prefix_score(self, monkeypatch):
        monkeypatch.setenv("FORGECODE_QUALITY_PYLINT_MIN_SCORE", "9.5")
        cfg = QualityGateConfig()
        assert cfg.pylint_min_score == 9.5

    def test_env_prefix_rank(self, monkeypatch):
        monkeypatch.setenv("FORGECODE_QUALITY_XENON_MAX_RANK", "C")
        cfg = QualityGateConfig()
        assert cfg.xenon_max_rank == "C"

    def test_env_prefix_require_tests(self, monkeypatch):
        monkeypatch.setenv("FORGECODE_QUALITY_REQUIRE_TESTS_PASS", "false")
        cfg = QualityGateConfig()
        assert cfg.require_tests_pass is False

    def test_env_invalid_mode_still_raises(self, monkeypatch):
        monkeypatch.setenv("FORGECODE_QUALITY_MODE", "banana")
        with pytest.raises(ValidationError):
            QualityGateConfig()


# ============================================================================
# CACHE — get_quality_config
# ============================================================================


class TestGetQualityConfig:
    def test_returns_instance(self):
        cfg = get_quality_config()
        assert isinstance(cfg, QualityGateConfig)

    def test_cached_between_calls(self):
        cfg1 = get_quality_config()
        cfg2 = get_quality_config()
        assert cfg1 is cfg2

    def test_cache_clear_reloads(self):
        cfg1 = get_quality_config()
        get_quality_config.cache_clear()
        cfg2 = get_quality_config()
        assert cfg1 is not cfg2
