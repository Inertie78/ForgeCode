# tools/ast/tool/_async_result.py

from __future__ import annotations

import asyncio
from typing import Any, Dict, Generator


class _AsyncResult:
    """
    Wrapper qui permet d'attendre ou d'utiliser directement
    un résultat de coroutine de manière synchrone.
    """

    def __init__(self, coro):
        self._coro = coro
        self._result: Dict[str, Any] | None = None
        self._done = False

    def _ensure_sync(self) -> Dict[str, Any]:
        """Exécute la coroutine en synchrone si nécessaire et retourne le résultat."""
        if not self._done:
            self._result = asyncio.run(self._coro)
            self._done = True
        # Après _done=True, _result est garanti non-None
        assert self._result is not None
        return self._result

    def __await__(self) -> Generator[Any, None, Dict[str, Any]]:
        """
        Implémente le protocole await.

        Retourne un Generator (pas un AsyncIterator) car c'est
        ce que Python attend de `__await__`.
        """
        if self._done:
            async def already() -> Dict[str, Any]:
                assert self._result is not None
                return self._result
            return already().__await__()

        async def runner() -> Dict[str, Any]:
            self._result = await self._coro
            self._done = True
            assert self._result is not None
            return self._result

        return runner().__await__()

    def __contains__(self, key) -> bool:
        return key in self._ensure_sync()

    def __getitem__(self, key):
        return self._ensure_sync()[key]

    def get(self, key, default=None):
        return self._ensure_sync().get(key, default)

    def __repr__(self) -> str:
        return repr(self._ensure_sync())
