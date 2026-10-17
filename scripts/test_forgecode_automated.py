#!/usr/bin/env python3
"""test_forgecode_automated.py — thin entry point for E2E tests.

Logic lives in scripts/e2e/ (config, workspace, runner, validators,
catalog, reporter).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from e2e.catalog import CATEGORIES, get_tests
from e2e.config import TEST_COMMAND_TIMEOUT, WORKSPACE
from e2e.reporter import generate_report
from e2e.runner import TestRunner
from e2e.validators import STATIC_VALIDATORS, make_apply_patch_validator
from e2e.workspace import WorkspaceManager


async def run_category(
    category: str,
    runner: TestRunner,
    workspace: WorkspaceManager,
) -> None:
    """Execute a single test category."""
    tests = get_tests()

    if category not in tests:
        available = ", ".join(tests.keys())
        raise ValueError(
            f"Unknown test category '{category}'. Available: {available}"
        )

    print()
    print("=" * 60)
    print(f"🧪 Tests: {category}")
    print("=" * 60)

    for name, command in tests[category]:
        # Reset before each test (per category rules)
        if category in {"ast", "autonomous", "patch"}:
            workspace.reset()
        elif category == "filesystem" and name not in {
            "Append to test.txt",
            "Delete file",
        }:
            workspace.reset()

        # Prerequisites for sequential fs tests
        if name in {"Append to test.txt", "Delete file"}:
            test_file = WORKSPACE / "test.txt"
            if not test_file.exists():
                test_file.write_text("Hello ForgeCode!\n", encoding="utf-8")

        # Full command
        full_command = command if command.startswith("/") else f"/auto {command}"

        # Validator
        validator = STATIC_VALIDATORS.get(name)
        if name == "Apply patch":
            validator = make_apply_patch_validator()

        # Expected success
        expected_success = None if name == "Check command safety" else True

        print(
            f"  ▶️  [{category}] {name} (timeout={TEST_COMMAND_TIMEOUT:.0f}s)",
            flush=True,
        )

        await runner.run_test(
            name=name,
            command=full_command,
            expected_success=expected_success,
            validator=validator,
        )

        # Post-test reset for mutating categories
        if category in {"ast", "autonomous"}:
            workspace.reset()

    workspace.reset()


async def run_all(
    runner: TestRunner,
    workspace: WorkspaceManager,
) -> dict:
    """Run all categories in order."""
    print("=" * 60)
    print("🚀 Starting ForgeCode Automated Tests")
    print("=" * 60)

    try:
        for category in CATEGORIES:
            await run_category(category, runner, workspace)
            runner.unload_models()
    finally:
        workspace.cleanup()
        runner.unload_models()

    return generate_report(runner.results)


async def main() -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description="ForgeCode Automated Tests")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument(
        "--test", "-t",
        choices=[*CATEGORIES, "all"],
        default="all",
        help="Test category to run",
    )
    args = parser.parse_args()

    runner = TestRunner(verbose=args.verbose)
    workspace = WorkspaceManager()

    try:
        workspace.prepare()

        if args.test == "all":
            report = await run_all(runner, workspace)
        else:
            try:
                await run_category(args.test, runner, workspace)
            finally:
                workspace.cleanup()
            report = generate_report(runner.results)

        return 1 if report["failed"] > 0 else 0

    except KeyboardInterrupt:
        print("\n⚠️ Tests interrupted by user")
        workspace.cleanup()
        return 130

    except Exception as exc:
        print(f"\n❌ Fatal error: {exc}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        workspace.cleanup()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
