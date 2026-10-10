# benchmarks/agentic/tasks/external_tests/async_conversion.py
# pylint: disable=import-error,import-outside-toplevel
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour async_conversion.

Vérifie que process_items est devenu async ET concurrent.
"""

import asyncio
import inspect
import os
import time

class TestAsyncConversion:
    def test_function_is_async(self):
        """process_items doit être une coroutine."""
        from sync_processor import process_items
        assert inspect.iscoroutinefunction(process_items), (
            "process_items must be an async function"
        )

    def test_result_correctness(self):
        """Le résultat doit être identique à la version sync."""
        from sync_processor import process_items
        result = asyncio.run(process_items([1, 2, 3, 4, 5]))
        assert result == [2, 4, 6, 8, 10]

    def test_empty_input(self):
        from sync_processor import process_items
        result = asyncio.run(process_items([]))
        assert result == []

    def test_concurrency_performance(self):
        """Test crucial : la version async doit être CONCURRENTE.

        5 items * 0.1s sleep = 0.5s en sync
        En async concurrent : ~0.1s
        """
        from sync_processor import process_items
        start = time.time()
        result = asyncio.run(process_items([1, 2, 3, 4, 5]))
        elapsed = time.time() - start
        assert result == [2, 4, 6, 8, 10]
        # Tolérance : 0.15s pour absorber les overheads
        assert elapsed < 0.25, (
            f"process_items took {elapsed:.2f}s for 5 items. "
            f"Expected ~0.1s (concurrent). "
            f"This suggests sequential execution."
        )

    def test_large_concurrency(self):
        """20 items * 0.1s = 2s en sync, ~0.1s en async."""
        from sync_processor import process_items
        items = list(range(20))
        start = time.time()
        result = asyncio.run(process_items(items))
        elapsed = time.time() - start
        assert len(result) == 20
        assert elapsed < 0.5, (
            f"process_items took {elapsed:.2f}s for 20 items. "
            f"Expected ~0.1s (concurrent)."
        )


def test_file_exists():
    assert os.path.exists("sync_processor.py")
