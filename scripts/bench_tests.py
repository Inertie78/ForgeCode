#!/usr/bin/env python3
# scripts/bench_tests.py

"""Test-suite performance regression tracker for ForgeCode.

Runs the full pytest suite, records the elapsed time in
``scripts/bench_history.json``, and fails (exit 1) when the
current run is more than ``REGRESSION_THRESHOLD_PCT`` slower
than the median of the last ``WINDOW_SIZE`` recorded runs.

Exit codes:
    0 — tests passed and no regression (or first run)
    1 — tests failed, or runtime regression above threshold
    2 — infrastructure error (pytest missing, timeout, bad JSON)

Usage:
    python scripts/bench_tests.py
    python scripts/bench_tests.py --no-forked
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

HISTORY_FILE = Path("scripts/bench_history.json")
REGRESSION_THRESHOLD_PCT = 20.0
WINDOW_SIZE = 5
PYTEST_TIMEOUT_SECONDS = 600  # hard cap; suite is ~75s today

# Regexes matching pytest's -q summary line, e.g.
#   "3212 passed, 1 deselected, 1 xfailed in 74.06s"
_SUMMARY_RE = re.compile(
    r"(?:(?P<failed>\d+) failed,\s*)?"
    r"(?:(?P<passed>\d+) passed)?"
    r"(?:.*?(?P<xfailed>\d+) xfailed)?"
    r"(?:.*?(?P<deselected>\d+) deselected)?"
    r".*in (?P<elapsed>[\d.]+)s"
)


# ---------------------------------------------------------------------------
# PYTEST EXECUTION
# ---------------------------------------------------------------------------


def _build_pytest_cmd(use_forked: bool) -> list[str]:
    """Return the pytest command line.

    ``--forked`` is added explicitly here so that the tracker
    always measures the full forked suite, even if the caller
    tweaks ``addopts`` locally.
    """
    cmd = [
        sys.executable, "-m", "pytest",
        "-q", "--no-header",
        "--durations=20",
    ]
    if use_forked:
        cmd.append("--forked")
    return cmd


def run_pytest(use_forked: bool) -> tuple[float, int, str]:
    """Run pytest and return (elapsed_seconds, exit_code, stdout).

    Raises:
        RuntimeError: if pytest exceeds ``PYTEST_TIMEOUT_SECONDS``.
    """
    cmd = _build_pytest_cmd(use_forked)
    print(f"🚀 Running: {' '.join(cmd)}")

    started = datetime.now(timezone.utc)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=PYTEST_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"pytest exceeded {PYTEST_TIMEOUT_SECONDS}s"
        ) from exc
    except FileNotFoundError as exc:
        raise RuntimeError(
            "pytest not found. Is the venv activated?"
        ) from exc

    elapsed = (datetime.now(timezone.utc) - started).total_seconds()
    return elapsed, proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# PARSING
# ---------------------------------------------------------------------------


def parse_summary(output: str) -> dict[str, int]:
    """Extract passed/xfailed/failed/deselected from pytest -q output.

    Returns zeros for any bucket not present (e.g. no failures).
    """
    matches = list(_SUMMARY_RE.finditer(output))
    if not matches:
        return {
            "passed": 0,
            "xfailed": 0,
            "failed": 0,
            "deselected": 0,
        }
    last = matches[-1]
    return {
        "passed": int(last.group("passed") or 0),
        "xfailed": int(last.group("xfailed") or 0),
        "failed": int(last.group("failed") or 0),
        "deselected": int(last.group("deselected") or 0),
    }


# ---------------------------------------------------------------------------
# HISTORY
# ---------------------------------------------------------------------------


def load_history() -> list[dict[str, Any]]:
    """Load bench history (empty list if the file is missing)."""
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Corrupted history file: {HISTORY_FILE}"
        ) from exc
    if not isinstance(data, list):
        raise RuntimeError(
            f"History file must contain a JSON array: {HISTORY_FILE}"
        )
    return data


def append_measurement(entry: dict[str, Any]) -> None:
    """Append an entry and persist the history."""
    history = load_history()
    history.append(entry)
    history.sort(key=lambda e: e.get("timestamp", ""))
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(
        json.dumps(history, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def compute_baseline(history: list[dict[str, Any]]) -> float | None:
    """Return the median elapsed time of the last WINDOW_SIZE runs.

    ``history`` must NOT include the current run (it is called
    before the current measurement is appended). Returns ``None``
    if the history is empty.
    """
    if not history:
        return None
    recent = history[-WINDOW_SIZE:]
    times = [e["elapsed_seconds"] for e in recent if "elapsed_seconds" in e]
    if not times:
        return None
    return statistics.median(times)


# ---------------------------------------------------------------------------
# METADATA HELPERS
# ---------------------------------------------------------------------------


def get_git_commit() -> str:
    """Return the short git SHA, or 'unknown' if not in a repo."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return out.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return "unknown"


def get_python_version() -> str:
    """Return the Python version as 'X.Y.Z'."""
    return platform.python_version()


# ---------------------------------------------------------------------------
# OUTPUT
# ---------------------------------------------------------------------------


def format_delta(delta_pct: float) -> str:
    """Format a delta with a status icon."""
    if delta_pct >= REGRESSION_THRESHOLD_PCT:
        return f"+{delta_pct:.1f}%  ⚠️  REGRESSION"
    if delta_pct > 0:
        return f"+{delta_pct:.1f}%  ⏸"
    if delta_pct < 0:
        return f"{delta_pct:.1f}%  ✅"
    return "0.0%  ⏸"


def print_report(
    elapsed: float,
    summary: dict[str, int],
    baseline: float | None,
    delta_pct: float | None,
) -> None:
    """Print a human-readable summary."""
    print()
    print("─" * 60)
    print("📊 BENCH REPORT")
    print("─" * 60)
    print(f"  Elapsed         : {elapsed:.2f}s")
    print(f"  Passed          : {summary['passed']}")
    print(f"  Failed          : {summary['failed']}")
    print(f"  Xfailed         : {summary['xfailed']}")
    print(f"  Deselected      : {summary['deselected']}")
    print(f"  Python          : {get_python_version()}")
    print(f"  Commit          : {get_git_commit()}")
    print("─" * 60)
    if baseline is None:
        print("  Baseline        : (first run — recorded)")
    else:
        print(f"  Baseline (median): {baseline:.2f}s")
        assert delta_pct is not None
        print(f"  Delta           : {format_delta(delta_pct)}")
    print("─" * 60)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Run the test suite and track its runtime.",
    )
    parser.add_argument(
        "--no-forked",
        action="store_true",
        help="Do NOT pass --forked to pytest (may hang).",
    )
    return parser.parse_args()


def main() -> int:
    """Entry point."""
    args = parse_args()
    use_forked = not args.no_forked

    try:
        elapsed, exit_code, output = run_pytest(use_forked)
    except RuntimeError as exc:
        print(f"❌ Infrastructure error: {exc}", file=sys.stderr)
        return 2

    summary = parse_summary(output)

    # 1) Tests failed → exit 1 immediately
    if exit_code != 0 or summary["failed"] > 0:
        print_report(elapsed, summary, None, None)
        print(f"\n❌ pytest failed (exit {exit_code})", file=sys.stderr)
        return 1

    # 2) Load history BEFORE appending so baseline excludes this run
    try:
        history = load_history()
    except RuntimeError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2

    baseline = compute_baseline(history)
    delta_pct = (
        (elapsed - baseline) / baseline * 100.0
        if baseline
        else None
    )

    # 3) Append current measurement
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elapsed_seconds": round(elapsed, 2),
        "passed": summary["passed"],
        "xfailed": summary["xfailed"],
        "failed": summary["failed"],
        "deselected": summary["deselected"],
        "python_version": get_python_version(),
        "git_commit": get_git_commit(),
    }
    try:
        append_measurement(entry)
    except OSError as exc:
        print(f"⚠️  Could not persist history: {exc}", file=sys.stderr)

    print_report(elapsed, summary, baseline, delta_pct)

    # 4) Regression check
    if delta_pct is not None and delta_pct >= REGRESSION_THRESHOLD_PCT:
        print(
            f"\n⚠️  Regression detected: "
            f"{delta_pct:+.1f}% vs baseline "
            f"(threshold: {REGRESSION_THRESHOLD_PCT:.0f}%)",
            file=sys.stderr,
        )
        return 1

    print("\n✅ OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
