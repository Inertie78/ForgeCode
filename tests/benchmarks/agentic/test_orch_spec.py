# tests/benchmarks/agentic/test_orch_spec.py

"""Tests de benchmarks.agentic.orch_spec."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.benchmarks.agentic.orch_spec import (
    DEFAULT_MODELS_CONFIG,
    ORCH_BACKEND,
    ORCH_DEVICE,
    ORCH_SPEC_PREFIX,
    OrchSpec,
    find_orch_spec,
    load_orch_specs,
)


class TestOrchSpec:
    def test_minimal(self):
        spec = OrchSpec(
            spec_id="orch::models.json",
            models_config_path=Path("config/models.json"),
        )
        assert spec.spec_id == "orch::models.json"
        assert spec.backend == ORCH_BACKEND
        assert spec.device == ORCH_DEVICE

    def test_from_path(self):
        spec = OrchSpec.from_path(Path("config/models.json"))
        assert spec.spec_id == f"{ORCH_SPEC_PREFIX}::models.json"
        assert spec.label == "forgecode.models.json"
        assert spec.models_config_path == Path("config/models.json")

    def test_from_path_with_label(self):
        spec = OrchSpec.from_path(
            Path("config/models.json"), label="Prod config"
        )
        assert spec.label == "Prod config"

    def test_empty_spec_id_rejected(self):
        with pytest.raises(ValueError, match="spec_id"):
            OrchSpec(spec_id="", models_config_path=Path("config/models.json"))

    def test_empty_path_rejected(self):
        with pytest.raises(ValueError, match="models_config_path"):
            OrchSpec(spec_id="x", models_config_path=None)  # type: ignore

    def test_frozen(self):
        spec = OrchSpec.from_path(Path("config/models.json"))
        with pytest.raises(Exception):  # FrozenInstanceError
            spec.spec_id = "other"  # type: ignore[misc]

    def test_to_dict(self):
        spec = OrchSpec.from_path(Path("config/models.json"))
        d = spec.to_dict()
        assert d["spec_id"] == "orch::models.json"
        assert d["backend"] == "orch"
        assert d["device"] == "multi"


class TestLoadOrchSpecs:
    def test_default(self):
        # Le fichier config/models.json doit exister
        specs = load_orch_specs()
        assert len(specs) == 1
        assert specs[0].spec_id == "orch::models.json"

    def test_custom_paths(self, tmp_path: Path):
        f1 = tmp_path / "a.json"
        f2 = tmp_path / "b.json"
        f1.write_text("{}", encoding="utf-8")
        f2.write_text("{}", encoding="utf-8")

        specs = load_orch_specs([f1, f2])
        assert len(specs) == 2
        assert specs[0].spec_id == "orch::a.json"
        assert specs[1].spec_id == "orch::b.json"

    def test_missing_file(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            load_orch_specs([tmp_path / "nope.json"])


class TestFindOrchSpec:
    def test_found(self):
        specs = [
            OrchSpec.from_path(Path("config/models.json")),
            OrchSpec.from_path(Path("config/other.json")),
        ]
        found = find_orch_spec(specs, "orch::other.json")
        assert found.spec_id == "orch::other.json"

    def test_not_found(self):
        specs = [OrchSpec.from_path(Path("config/models.json"))]
        with pytest.raises(ValueError, match="not found"):
            find_orch_spec(specs, "orch::z.json")
