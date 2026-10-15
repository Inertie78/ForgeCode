# tests/core/test_config_loader.py

import pytest
from pathlib import Path
from forgecode.models.core.config_loader import load_config


def test_load_config_ok(tmp_path):
    p = tmp_path / "forgecode.models.json"
    p.write_text('{"models": [{"name": "x", "model_name": "m", "backend": "b"}]}')

    data = load_config(p)
    assert "models" in data
    assert data["models"][0]["name"] == "x"


def test_load_config_missing_models(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text('{"wrong": 123}')

    with pytest.raises(ValueError):
        load_config(p)
