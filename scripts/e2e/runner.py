# scripts/e2e/runner.py

"""Command runner and test execution for E2E tests.

Responsible for:
- Calling the ForgeCode orchestrator with a command.
- Normalizing the result to (success, output, metadata).
- Running a test with an optional validator.
- Sharing the ModelManager across tests (avoid reloading models).
"""

from __future__ import annotations

import asyncio
import gc
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple

from e2e.config import PROJECT_ROOT, TEST_COMMAND_TIMEOUT, WORKSPACE


@dataclass
class TestResult:
    """Result of a single test."""

    name: str
    command: str
    success: bool
    output: str

    error: Optional[str] = None
    duration: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class TestRunner:
    """Execute commands via the orchestrator and collect results."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results: list[TestResult] = []
        self._model_manager: Any = None
        self.logger = None

        try:
            from forgecode.core.logger import LoggerManager
            self.logger = LoggerManager.get_logger("e2e.runner")
        except Exception:
            self.logger = None

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------

    def log(self, message: str, level: str = "INFO") -> None:
        if self.verbose or level in {"ERROR", "WARNING"}:
            print(f"[{level}] {message}")

    # ------------------------------------------------------------------
    # Model manager lifecycle
    # ------------------------------------------------------------------

    def unload_models(self) -> None:
        """Free all loaded models (best-effort)."""
        if self._model_manager is None:
            return

        try:
            unload_all = getattr(self._model_manager, "unload_all", None)
            if callable(unload_all):
                unload_all()
                self.log("Models unloaded (public API)", "INFO")
                return

            registry = getattr(self._model_manager, "_registry", None)
            if registry is None:
                return

            loader = getattr(self._model_manager, "_loader", None)
            list_method = getattr(registry, "list", None)
            if not callable(list_method):
                return

            names = list_method()
            if not isinstance(names, (list, tuple, set)):
                return

            for name in names:
                try:
                    get_entry = getattr(registry, "get_entry", None)
                    if not callable(get_entry):
                        continue
                    entry = get_entry(name)
                    if not isinstance(entry, dict):
                        continue
                    instance = entry.get("instance")
                    if instance is not None:
                        unload = getattr(loader, "unload", None)
                        if callable(unload):
                            unload(entry, name)
                        else:
                            entry["instance"] = None
                except Exception:
                    pass

            gc.collect()
            self.log("Models unloaded (fallback)", "INFO")

        except Exception as exc:
            self.log(f"Unload failed: {exc}", "WARNING")

    # ------------------------------------------------------------------
    # Command execution
    # ------------------------------------------------------------------

    async def run_command(
        self, command: str
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """Execute a command via the orchestrator."""
        try:
            from forgecode.agents.orchestrator.base import AgentOrchestrator
            from forgecode.models.core.bootstrap import load_models_from_config

            if self._model_manager is None:
                models_config = PROJECT_ROOT / "config" / "models.json"
                self._model_manager = load_models_from_config(models_config)
                if self._model_manager is None:
                    return (
                        False,
                        "Unable to load model manager from configuration",
                        {"error": "load_models_from_config() returned None"},
                    )

            orchestrator = AgentOrchestrator(
                model_manager=self._model_manager,
                workspace_root=str(WORKSPACE),
            )

            try:
                result = await asyncio.wait_for(
                    orchestrator.handle(command),
                    timeout=TEST_COMMAND_TIMEOUT,
                )
            except asyncio.TimeoutError:
                self.log(
                    f"⏱️ Test timeout after {TEST_COMMAND_TIMEOUT:.0f}s: {command}",
                    "ERROR",
                )
                return (
                    False,
                    f"Test timeout after {TEST_COMMAND_TIMEOUT:.0f}s",
                    {"error": "timeout", "timeout_s": TEST_COMMAND_TIMEOUT},
                )
            finally:
                try:
                    del orchestrator
                except NameError:
                    pass
                gc.collect()

            return self._normalize_command_result(result)

        except ImportError as exc:
            self.log(f"Import error: {exc}", "ERROR")
            return (
                False,
                f"Import error: {exc}",
                {"error": str(exc), "exception_type": type(exc).__name__},
            )
        except Exception as exc:
            self.log(f"Error executing '{command}': {exc}", "ERROR")
            return (
                False,
                str(exc),
                {"error": str(exc), "exception_type": type(exc).__name__},
            )

    @staticmethod
    def _normalize_command_result(
        result: Any,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """Normalize an orchestrator result to (success, output, metadata)."""
        if result is None:
            return (False, "CommandRouter returned None", {"error": "None"})

        if isinstance(result, bool):
            return (
                result,
                "OK" if result else "failure",
                {},
            )

        if isinstance(result, dict):
            success = result.get("success", result.get("ok", False))
            output = result.get("output", result.get("message", ""))
            error = result.get("error")
            metadata = result.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            if error:
                metadata = {**metadata, "error": str(error)}
            return bool(success), str(output), metadata

        success = getattr(result, "success", None)
        output = getattr(result, "output", None)
        error = getattr(result, "error", None)
        metadata = getattr(result, "metadata", None)

        if success is not None:
            if not isinstance(metadata, dict):
                metadata = {}
            if error:
                metadata = {**metadata, "error": str(error)}
            if output is None and error:
                output_text = str(error)
            elif output is not None:
                output_text = str(output)
            else:
                output_text = ""
            return bool(success), output_text, metadata

        status = getattr(result, "status", None)
        if status is not None:
            status_text = str(status).upper()
            success = status_text in {"OK", "SUCCESS", "PASS", "PASSED", "DONE"}
            return success, str(result), {"status": status_text}

        return True, str(result), {}

    # ------------------------------------------------------------------
    # Test execution
    # ------------------------------------------------------------------

    async def run_test(
        self,
        name: str,
        command: str,
        expected_success: Optional[bool] = True,
        validator: Optional[Callable[[], None]] = None,
    ) -> TestResult:
        """Run a command, compare to expected_success, apply validator."""
        self.log(f"Running test: {name}")
        if self.verbose:
            self.log(f"  Command: {command}", "DEBUG")

        start = time.monotonic()
        success, output, metadata = await self.run_command(command)
        duration = time.monotonic() - start

        test_passed: bool
        error: Optional[str] = None

        if expected_success is None:
            test_passed = True
        elif success == expected_success:
            test_passed = True
        else:
            test_passed = False
            if expected_success:
                error = f"Expected success but got failure: {output[:500]}"
            else:
                error = "Expected failure but got success"

        if test_passed and validator is not None:
            try:
                validator()
                metadata = {**metadata, "validated": True}
            except AssertionError as exc:
                test_passed = False
                error = f"Validation failed: {exc}"
                metadata = {**metadata, "validated": False}
            except Exception as exc:
                test_passed = False
                error = f"Validation error: {type(exc).__name__}: {exc}"
                metadata = {**metadata, "validated": False}

        result = TestResult(
            name=name,
            command=command,
            success=test_passed,
            output=output[:500] + ("..." if len(output) > 500 else ""),
            error=error,
            duration=duration,
            metadata=metadata,
        )
        self.results.append(result)

        status = "✅" if result.success else "❌"
        self.log(f"{status} {name} ({duration:.2f}s)")
        if result.error and self.verbose:
            self.log(result.error, "ERROR")

        return result
