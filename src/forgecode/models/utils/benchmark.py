# models/utils/benchmark.py

from __future__ import annotations

import time
from typing import TypedDict

from ..core.base import CompletionRequest
from ..core.model_manager import ModelManager


class BenchmarkResult(TypedDict):
    model: str
    avg_time_s: float
    avg_tokens: float
    tokens_per_s: float


async def benchmark_model(
    mm: ModelManager,
    model_name: str,
    prompt: str = "Explique-moi la programmation fonctionnelle en 3 points.",
    runs: int = 2,
) -> BenchmarkResult:
    if runs <= 0:
        raise ValueError("runs must be greater than 0")

    model = mm.get(model_name)
    cfg = model.config

    req = CompletionRequest(
        system_prompt="Tu es un assistant concis.",
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        tools=None,
        tool_choice=None,
        config=cfg,
    )

    times: list[float] = []
    tokens_out: list[int] = []

    for _ in range(runs):
        start = time.perf_counter()

        res = await model.complete(req)

        elapsed = time.perf_counter() - start

        times.append(elapsed)
        tokens_out.append(len(res.text.split()))

    avg_time = sum(times) / len(times)
    avg_tokens = sum(tokens_out) / len(tokens_out)

    return {
        "model": model_name,
        "avg_time_s": avg_time,
        "avg_tokens": avg_tokens,
        "tokens_per_s": avg_tokens / avg_time if avg_time > 0 else 0.0,
    }


async def benchmark_all(
    mm: ModelManager,
    names: list[str],
) -> list[BenchmarkResult]:
    results: list[BenchmarkResult] = []

    for name in names:
        results.append(
            await benchmark_model(mm, name)
        )

    return sorted(
        results,
        key=lambda result: -result["tokens_per_s"],
    )
