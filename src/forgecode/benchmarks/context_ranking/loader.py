# benchmarks/context_ranking/loader.py

"""Dataset loader for the ranking benchmark.

A dataset is a JSON file with the following structure:

    {
        "name": "forgecode_queries",
        "description": "...",
        "root": "src/forgecode",
        "queries": [
            {"query": "...", "expected": "path/to/file.py"},
            ...
        ]
    }

The loader validates:
- The file exists and is valid JSON.
- Required top-level keys are present.
- Each query has non-empty "query" and "expected" strings.
- "expected" is a relative path (no leading "/").
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


# ---------------------------------------------------------------------------
# Public data model
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Query:
    """A single (query, expected_file) pair."""

    query: str
    expected: str


@dataclass(frozen=True, slots=True)
class Dataset:
    """A loaded ranking benchmark dataset."""

    name: str
    description: str
    root: Path
    queries: tuple[Query, ...]

    @property
    def size(self) -> int:
        return len(self.queries)


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------


class DatasetError(ValueError):
    """Raised when a dataset is missing or malformed."""


def load_dataset(path: str | Path) -> Dataset:
    """Load and validate a dataset from `path`.

    Args:
        path: Path to the dataset JSON file.

    Returns:
        A validated `Dataset`.

    Raises:
        DatasetError: file missing, JSON invalid, or schema invalid.
    """
    file_path = Path(path)

    if not file_path.is_file():
        raise DatasetError(f"Dataset not found: {file_path}")

    try:
        raw = file_path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetError(
            f"Failed to read dataset {file_path}: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise DatasetError(
            f"Dataset must be a JSON object, got {type(data).__name__}"
        )

    name = _require_str(data, "name", file_path)
    description = _require_str(data, "description", file_path)
    root_str = _require_str(data, "root", file_path)

    queries_raw = data.get("queries")
    if not isinstance(queries_raw, list) or not queries_raw:
        raise DatasetError(
            f"Dataset {file_path}: 'queries' must be a non-empty list"
        )

    queries = tuple(
        _parse_query(item, idx, file_path)
        for idx, item in enumerate(queries_raw)
    )

    # Deduplicate by query string (keep first occurrence).
    seen: set[str] = set()
    unique_queries: list[Query] = []
    for q in queries:
        if q.query in seen:
            continue
        seen.add(q.query)
        unique_queries.append(q)

    return Dataset(
        name=name,
        description=description,
        root=Path(root_str),
        queries=tuple(unique_queries),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _require_str(data: dict, key: str, path: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DatasetError(
            f"Dataset {path}: '{key}' must be a non-empty string"
        )
    return value.strip()


def _parse_query(item: object, idx: int, path: Path) -> Query:
    if not isinstance(item, dict):
        raise DatasetError(
            f"Dataset {path}: query #{idx} must be an object"
        )

    query = item.get("query")
    expected = item.get("expected")

    if not isinstance(query, str) or not query.strip():
        raise DatasetError(
            f"Dataset {path}: query #{idx} 'query' must be a non-empty string"
        )
    if not isinstance(expected, str) or not expected.strip():
        raise DatasetError(
            f"Dataset {path}: query #{idx} 'expected' must be a non-empty string"
        )
    if expected.startswith("/") or expected.startswith("\\"):
        raise DatasetError(
            f"Dataset {path}: query #{idx} 'expected' must be a relative path "
            f"(got absolute: {expected!r})"
        )

    return Query(query=query.strip(), expected=expected.strip())


__all__ = [
    "Query",
    "Dataset",
    "DatasetError",
    "load_dataset",
]
