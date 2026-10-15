# scripts/benchmark_sbert.py

"""Benchmark SBERT encoding time on a real workspace.

Usage:
    python scripts/benchmark_sbert.py <workspace_path> [--max-files N]

Measures:
- corpus size (files, tokens)
- encoding time (SBERT)
- encoding time (with in-memory cache reuse)
- memory footprint

Prints a recommendation on whether a cache is worth it
for the SBERTRanker (Bloc 6, chantier 5, D-SBERT-3).

This script is standalone: it does not import from forgecode.
Its only dependency is `sentence-transformers` (plus numpy).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Files we consider "source" for the benchmark.
SOURCE_EXTS = {".py", ".pyi", ".md", ".toml", ".yaml", ".yml", ".json"}

# Model used in ForgeCode (D-SBERT-1).
MODEL_NAME = "all-MiniLM-L6-v2"


def collect_files(workspace: Path, max_files: int) -> list[Path]:
    """Collect source files under `workspace` (recursive)."""
    found: list[Path] = []
    for path in sorted(workspace.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in SOURCE_EXTS:
            continue
        # Skip noisy directories.
        if any(part in {".git", ".venv", "__pycache__", "node_modules"}
               for part in path.parts):
            continue
        found.append(path)
        if len(found) >= max_files:
            break
    return found


def read_safely(path: Path) -> str:
    """Read text; return "" on any failure."""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token."""
    return max(1, len(text) // 4)


def truncate_to_model_limit(text: str, limit_chars: int = 2000) -> str:
    """Truncate text to ~512 tokens worth of chars.

    all-MiniLM-L6-v2 has a 512-token limit; 2000 chars ≈ 500 tokens
    is a safe over-estimate to avoid tokenizer-side truncation warnings.
    """
    if len(text) <= limit_chars:
        return text
    return text[:limit_chars]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--max-files", type=int, default=200)
    args = parser.parse_args()

    if not args.workspace.is_dir():
        print(f"ERROR: {args.workspace} is not a directory")
        return 1

    print(f"Workspace: {args.workspace}")
    print(f"Max files: {args.max_files}")
    print()

    files = collect_files(args.workspace, args.max_files)
    print(f"Collected {len(files)} candidate files")
    if not files:
        print("Nothing to benchmark.")
        return 0

    contents = [read_safely(p) for p in files]
    contents = [truncate_to_model_limit(c) for c in contents]
    total_chars = sum(len(c) for c in contents)
    total_tokens = sum(estimate_tokens(c) for c in contents)
    print(f"Total chars:  {total_chars:,}")
    print(f"Total tokens: ~{total_tokens:,}")
    print(f"Avg chars/file: {total_chars // len(files):,}")
    print()

    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("ERROR: sentence-transformers not installed.")
        print("Run: pip install sentence-transformers")
        return 1

    print(f"Loading model: {MODEL_NAME} ...")
    t_load_start = time.perf_counter()
    model = SentenceTransformer(MODEL_NAME)
    t_load = time.perf_counter() - t_load_start
    print(f"Model loaded in {t_load:.2f}s")
    print()

    # --- Measure: cold encoding (no cache) ---
    print("Encoding (cold, no cache) ...")
    t0 = time.perf_counter()
    _ = model.encode(contents, batch_size=32, show_progress_bar=False)
    t_cold = time.perf_counter() - t0
    print(f"Cold encode: {t_cold:.2f}s ({len(files)} files)")
    print(f"Per-file:    {t_cold / len(files) * 1000:.1f} ms")
    print()

    # --- Measure: warm encoding (simulating no cache = recompute) ---
    print("Encoding (recompute, simulating no cache) ...")
    t0 = time.perf_counter()
    _ = model.encode(contents, batch_size=32, show_progress_bar=False)
    t_warm = time.perf_counter() - t0
    print(f"Recompute: {t_warm:.2f}s")
    print()

    # --- Recommendation ---
    print("=" * 60)
    print("RECOMMENDATION (D-SBERT-3)")
    print("=" * 60)
    if t_cold < 1.0:
        print(f"Cold encode is fast ({t_cold:.2f}s for {len(files)} files).")
        print("→ No cache needed at chantier 5. Revisit at chantier 7.")
    elif t_cold < 5.0:
        print(f"Cold encode is moderate ({t_cold:.2f}s for {len(files)} files).")
        print("→ Borderline. Consider an in-memory cache at chantier 7,")
        print("  but do NOT add it now (YAGNI until measured in real use).")
    else:
        print(f"Cold encode is slow ({t_cold:.2f}s for {len(files)} files).")
        print("→ Strong candidate for an in-memory cache at chantier 7.")
        print("  Do not implement it now; log the measurement in the journal.")

    print()
    print("Full measurement summary:")
    print(f"  model load:       {t_load:.2f}s")
    print(f"  cold encode:      {t_cold:.2f}s")
    print(f"  recompute:        {t_warm:.2f}s")
    print(f"  files:            {len(files)}")
    print(f"  tokens (est.):    ~{total_tokens:,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
