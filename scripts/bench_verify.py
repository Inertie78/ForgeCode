#!/usr/bin/env python3
"""Verify that benchmark tasks have valid external test files.

Usage:
    python3 scripts/bench_verify.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

TASKS_DIR = Path("src/forgecode/benchmarks/agentic/tasks")


def main() -> int:
    if not TASKS_DIR.is_dir():
        print(f"❌ Tasks directory not found: {TASKS_DIR}", file=sys.stderr)
        return 1

    print("🔍 Vérification des tâches de bench...")
    missing = 0
    for f in sorted(TASKS_DIR.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"  ❌ {f.stem:<35} : JSON invalide ({exc})")
            missing += 1
            continue

        ext = data.get("expected", {}).get("external_tests", "")
        if not ext:
            print(f"  ⚪ {f.stem:<35} : (pas de tests externes)")
            continue

        ext_path = TASKS_DIR / ext
        if ext_path.exists():
            print(f"  ✅ {f.stem:<35} : {ext}")
        else:
            print(f"  ❌ {f.stem:<35} : {ext} (MANQUANT)")
            missing += 1

    if missing:
        print(f"\n❌ {missing} tâche(s) invalide(s).")
        return 1
    print("\n✅ Toutes les tâches sont valides.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
