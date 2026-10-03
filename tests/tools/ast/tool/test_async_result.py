# tests/tools/ast/tool/test_async_result.py

import pytest

from forgecode.tools.ast.tool._async_result import _AsyncResult


async def _simple_coro():
    return {"key": "value", "num": 42}


@pytest.mark.asyncio
class TestAwait:
    async def test_await_returns_result(self):
        r = _AsyncResult(_simple_coro())
        result = await r
        assert result == {"key": "value", "num": 42}

    async def test_await_twice(self):
        r = _AsyncResult(_simple_coro())
        await r
        # Deuxième await : le résultat est caché
        result = await r
        assert result == {"key": "value", "num": 42}


class TestSyncAccess:
    def test_getitem(self):
        r = _AsyncResult(_simple_coro())
        assert r["key"] == "value"
        assert r["num"] == 42

    def test_contains(self):
        r = _AsyncResult(_simple_coro())
        assert "key" in r
        assert "missing" not in r

    def test_get_with_default(self):
        r = _AsyncResult(_simple_coro())
        assert r.get("key") == "value"
        assert r.get("missing") is None
        assert r.get("missing", "default") == "default"

    def test_repr(self):
        r = _AsyncResult(_simple_coro())
        s = repr(r)
        assert "key" in s or "value" in s


class TestSyncAccessThenSyncAccess:
    def test_sync_then_sync(self):
        """Deux accès synchrones : le résultat est caché."""
        r = _AsyncResult(_simple_coro())
        assert r["key"] == "value"
        assert r["key"] == "value"  # cached
