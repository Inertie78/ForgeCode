# core/async_io.py

"""Safe async I/O primitives with dedicated pool + hard timeout.

Why not aiofiles?
    aiofiles uses asyncio's *global* default ThreadPoolExecutor. Any
    test (or library) that leaves a worker blocked saturates that pool
    and hangs every subsequent aiofiles.open() call process-wide.

    With a dedicated pool, a hung worker only affects its own calls.
    With a hard timeout, the caller is guaranteed to return within
    ``_DEFAULT_TIMEOUT_S``.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


_IO_POOL = ThreadPoolExecutor(
    max_workers=8,
    thread_name_prefix="safe_io",
)

_DEFAULT_TIMEOUT_S = 10.0


def _read_text_sync(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _write_text_sync(path: str, content: str) -> int:
    with open(path, "w", encoding="utf-8") as f:
        return f.write(content)


def _append_text_sync(path: str, content: str) -> int:
    with open(path, "a", encoding="utf-8") as f:
        return f.write(content)


async def async_read_text(
    path: str | Path,
    *,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
) -> str:
    """Read a file as UTF-8 text, with dedicated pool + hard timeout."""
    loop = asyncio.get_running_loop()
    return await asyncio.wait_for(
        loop.run_in_executor(_IO_POOL, _read_text_sync, str(path)),
        timeout=timeout_s,
    )


def _read_lines_sync(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.readlines()


async def async_read_lines(
    path: str | Path,
    *,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
) -> list[str]:
    """Read a file as a list of lines, with dedicated pool + timeout."""
    loop = asyncio.get_running_loop()
    return await asyncio.wait_for(
        loop.run_in_executor(_IO_POOL, _read_lines_sync, str(path)),
        timeout=timeout_s,
    )


async def async_write_text(
    path: str | Path,
    content: str,
    *,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
) -> int:
    """Write ``content`` to ``path`` as UTF-8, with dedicated pool + timeout."""
    loop = asyncio.get_running_loop()
    return await asyncio.wait_for(
        loop.run_in_executor(
            _IO_POOL, _write_text_sync, str(path), content
        ),
        timeout=timeout_s,
    )


async def async_append_text(
    path: str | Path,
    content: str,
    *,
    timeout_s: float = _DEFAULT_TIMEOUT_S,
) -> int:
    """Append ``content`` to ``path`` as UTF-8, with dedicated pool + timeout."""
    loop = asyncio.get_running_loop()
    return await asyncio.wait_for(
        loop.run_in_executor(
            _IO_POOL, _append_text_sync, str(path), content
        ),
        timeout=timeout_s,
    )


def shutdown_pool() -> None:
    """Shutdown the dedicated pool (for tests / process exit)."""
    _IO_POOL.shutdown(wait=False, cancel_futures=True)


__all__ = [
    "async_read_text",
    "async_read_lines",
    "async_write_text",
    "async_append_text",
    "shutdown_pool",
]
