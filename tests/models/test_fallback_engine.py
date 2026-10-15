# tests/models/test_fallback_engine.py

import pytest
from forgecode.models.fallback.fallback_engine import FallbackEngine


class DummyModel:
    def __init__(self, cfg): pass
    async def complete(self, req):
        if req == "fail":
            raise RuntimeError("boom")
        return "ok"


class DummyRegistry:
    def __init__(self):
        self._reg = {
            "a": {"backend": "dummy", "config": None, "instance": None},
            "b": {"backend": "dummy", "config": None, "instance": None},
        }
        self._fallback = {"a": "b"}

    def get_entry(self, name): return self._reg[name]
    def get_fallback(self, name): return self._fallback.get(name)


class DummyLoader:
    def load(self, entry, name):
        return DummyModel(None)


@pytest.mark.asyncio
async def test_fallback_engine():
    f = FallbackEngine()
    r = DummyRegistry()
    l = DummyLoader()

    out = await f.safe_complete(r, l, "a", "ok")
    assert out == "ok"
