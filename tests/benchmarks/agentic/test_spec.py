# tests/benchmarks/agentic/test_spec.py

"""Tests de benchmarks.agentic.spec."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from forgecode.benchmarks.agentic.spec import (
    DEFAULT_SPECS_PATH,
    LLMSpec,
    VALID_BACKENDS,
    VALID_DEVICES,
    build_llm,
    find_spec,
    load_specs,
    unload_llm,
)


# ---------------------------------------------------------------------------
# LLMSpec — validation
# ---------------------------------------------------------------------------


class TestLLMSpecValidation:
    def test_minimal_ollama(self):
        spec = LLMSpec(
            spec_id="s1", canonical_id="test-canonical", backend="ollama", model_id="llama3.1:8b"
        )
        assert spec.device == "auto"
        assert spec.n_gpu_layers == 0

    def test_minimal_llama_cpp(self):
        spec = LLMSpec(
            spec_id="s2", canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/tmp/x.gguf",
        )
        assert spec.model_path == "/tmp/x.gguf"

    def test_invalid_backend(self):
        with pytest.raises(ValueError, match="Unknown backend"):
            LLMSpec(spec_id="s", canonical_id="test-canonical", backend="vllm", model_id="m")

    def test_invalid_device(self):
        with pytest.raises(ValueError, match="Unknown device"):
            LLMSpec(
                spec_id="s", canonical_id="test-canonical",
                backend="ollama",
                model_id="m",
                device="tpu",
            )

    def test_llama_cpp_requires_model_path(self):
        with pytest.raises(ValueError, match="no model_path"):
            LLMSpec(spec_id="s", canonical_id="test-canonical", backend="llama_cpp", model_id="m")


# ---------------------------------------------------------------------------
# Sérialisation
# ---------------------------------------------------------------------------


class TestLLMSpecSerialization:
    def test_to_dict_roundtrip(self):
        spec = LLMSpec(
            spec_id="s", canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/tmp/x.gguf",
            device="gpu",
            n_gpu_layers=-1,
        )
        d = spec.to_dict()
        spec2 = LLMSpec.from_dict(d)
        assert spec == spec2

    def test_frozen(self):
        spec = LLMSpec(spec_id="s", canonical_id="test-canonical", backend="ollama", model_id="m")
        with pytest.raises(Exception):  # FrozenInstanceError
            spec.spec_id = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Chargement
# ---------------------------------------------------------------------------


class TestLoadSpecs:
    def test_default_file_exists(self):
        assert DEFAULT_SPECS_PATH.exists()
        specs = load_specs()
        assert len(specs) >= 1
        assert all(isinstance(s, LLMSpec) for s in specs)

    def test_load_from_custom_file(self):
        data = {
            "specs": [
                {
                    "spec_id": "a",
                    "canonical_id": "test-canonical",
                    "backend": "ollama",
                    "model_id": "m1",
                },
                {
                    "spec_id": "b",
                    "canonical_id": "test-canonical",
                    "backend": "ollama",
                    "model_id": "m2",
                },
            ]
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            json.dump(data, f)
            path = Path(f.name)

        try:
            specs = load_specs(path)
            assert len(specs) == 2
            assert specs[0].spec_id == "a"
            assert specs[0].canonical_id == "test-canonical"
        finally:
            path.unlink()

    def test_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_specs(Path("/nonexistent/specs.json"))

    def test_invalid_format_not_dict(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            json.dump([1, 2, 3], f)
            path = Path(f.name)

        try:
            with pytest.raises(ValueError, match="Invalid specs file format"):
                load_specs(path)
        finally:
            path.unlink()

    def test_invalid_format_no_specs_key(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            json.dump({"other": []}, f)
            path = Path(f.name)

        try:
            with pytest.raises(ValueError, match="Invalid specs file format"):
                load_specs(path)
        finally:
            path.unlink()


# ---------------------------------------------------------------------------
# find_spec
# ---------------------------------------------------------------------------


class TestFindSpec:
    def test_found(self):
        specs = [
            LLMSpec(spec_id="a", canonical_id="test-canonical", backend="ollama", model_id="m"),
            LLMSpec(spec_id="b", canonical_id="test-canonical", backend="ollama", model_id="m"),
        ]
        assert find_spec(specs, "b").spec_id == "b"

    def test_not_found(self):
        specs = [LLMSpec(spec_id="a", canonical_id="test-canonical", backend="ollama", model_id="m")]
        with pytest.raises(ValueError, match="not found"):
            find_spec(specs, "z")


# ---------------------------------------------------------------------------
# build_llm — résolution device → n_gpu_layers
# ---------------------------------------------------------------------------


class TestBuildLLMResolution:
    def test_device_cpu_resolves_to_0(self):
        spec = LLMSpec(
            spec_id="s", canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/tmp/x.gguf",
            device="cpu",
        )
        # On ne peut pas instancier sans GGUF réel, donc on teste
        # la fonction interne de résolution
        from forgecode.benchmarks.agentic.spec import _resolve_gpu_layers

        assert _resolve_gpu_layers(spec) == 0

    def test_device_gpu_resolves_to_minus_1(self):
        from forgecode.benchmarks.agentic.spec import _resolve_gpu_layers

        spec = LLMSpec(
            spec_id="s", canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/tmp/x.gguf",
            device="gpu",
        )
        assert _resolve_gpu_layers(spec) == -1

    def test_device_auto_resolves_to_minus_1(self):
        from forgecode.benchmarks.agentic.spec import _resolve_gpu_layers

        spec = LLMSpec(
            spec_id="s", canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/tmp/x.gguf",
            device="auto",
        )
        assert _resolve_gpu_layers(spec) == -1

    def test_explicit_n_gpu_layers_wins(self):
        from forgecode.benchmarks.agentic.spec import _resolve_gpu_layers

        spec = LLMSpec(
            spec_id="s", canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/tmp/x.gguf",
            device="cpu",
            n_gpu_layers=20,
        )
        assert _resolve_gpu_layers(spec) == 20


# ---------------------------------------------------------------------------
# unload_llm
# ---------------------------------------------------------------------------


class TestUnloadLLM:
    def test_unload_never_raises(self):
        class FakeLLM:
            config = type("C", (), {"model_name": "m", "api_url": "http://x"})()

        # Ne doit pas lever même sur un objet inconnu
        unload_llm(FakeLLM())  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------


class TestConstants:
    def test_valid_backends(self):
        assert "ollama" in VALID_BACKENDS
        assert "llama_cpp" in VALID_BACKENDS

    def test_valid_devices(self):
        assert set(VALID_DEVICES) == {"cpu", "gpu", "auto"}
