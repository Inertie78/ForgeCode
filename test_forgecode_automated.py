#!/usr/bin/env python3
"""
test_forgecode_automated.py

Suite de tests automatisés pour ForgeCode.

Principes :
- workspace de test contrôlé ;
- fixture hello.py comme source de vérité ;
- restauration du workspace avant les tests mutationnels ;
- validation réelle des effets produits ;
- catégories indépendantes ;
- rapport JSON reproductible ;
- support de --test CATEGORY ;
- nettoyage garanti en cas d'erreur/interruption ;
- aucun fichier source du projet ne doit être modifié volontairement ;
- aucun lancement de la CLI interactive main.py.
"""

from __future__ import annotations

import os
import tempfile
import argparse
import ast
import asyncio
import json
import shutil
import sys
import time

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


# ============================================================================
# FORCER TEMPFILE À UTILISER /tmp/
# ============================================================================

os.environ['TMPDIR'] = '/tmp/'
tempfile.tempdir = '/tmp/'


# ============================================================================
# PATHS
# ============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent

WORKSPACE = PROJECT_ROOT / "workspace"
FIXTURES = WORKSPACE / "tests" / "fixtures"

HELLO_FIXTURE = FIXTURES / "hello.py"
HELLO_FILE = WORKSPACE / "hello.py"

REPORT_FILE = WORKSPACE / "test_report.json"

# Contenu exact de la fonction greet() dans la fixture hello.py.
# Utilisé pour vérifier que l'édition AST a bien remplacé le corps.
LEGACY_GREET_BODY = '"Hello, " + name'

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(PROJECT_ROOT),
    )

# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class TestResult:
    """Résultat d'un test."""

    name: str
    command: str
    success: bool
    output: str

    error: Optional[str] = None
    duration: float = 0.0

    metadata: Dict[str, Any] = field(
        default_factory=dict
    )


# ============================================================================
# TESTER
# ============================================================================

class ForgeCodeTester:
    """Testeur automatisé et reproductible pour ForgeCode."""

    CATEGORIES = (
        "filesystem",
        "ast",
        "patch",
        "project",
        "shell",
        "web",
        "git",
        "autonomous",
        "system",
        "slash",
    )

    CONTROLLED_FILES = (
        "test.txt",
        "factorial.py",
        "test_factorial.py",
    )

    CONTROLLED_DIRS = (
        "src",
    )

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results: List[TestResult] = []
        self.logger = None

        # 🆕 ModelManager partagé entre tous les tests
        # Évite de recharger les modèles à chaque appel (sinon OOM)
        self._model_manager: Any = None

        try:
            from core.logger import LoggerManager
            self.logger = LoggerManager.get_logger("test_automated")
        except Exception:
            self.logger = None

    # ======================================================================
    # LOGGING
    # ======================================================================

    def log(
        self,
        message: str,
        level: str = "INFO",
    ) -> None:
        """Affiche un message de log."""

        if self.verbose or level in {
            "ERROR",
            "WARNING",
        }:
            print(
                f"[{level}] {message}"
            )

    # ======================================================================
    # WORKSPACE
    # ======================================================================

    def prepare_workspace(self) -> None:
        """Prépare le workspace de test."""

        WORKSPACE.mkdir(
            parents=True,
            exist_ok=True,
        )

        FIXTURES.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not HELLO_FIXTURE.is_file():
            raise FileNotFoundError(
                f"Missing test fixture: "
                f"{HELLO_FIXTURE}"
            )

        self.reset_workspace()

    def reset_workspace(self) -> None:
        """Remet le workspace dans son état de référence."""

        WORKSPACE.mkdir(
            parents=True,
            exist_ok=True,
        )

        for filename in self.CONTROLLED_FILES:
            path = WORKSPACE / filename

            if path.is_file() or path.is_symlink():
                path.unlink()

        for dirname in self.CONTROLLED_DIRS:
            path = WORKSPACE / dirname

            if path.is_dir():
                shutil.rmtree(path)

            elif path.exists() or path.is_symlink():
                path.unlink()

        shutil.copy2(
            HELLO_FIXTURE,
            HELLO_FILE,
        )

    def cleanup_workspace(self) -> None:
        """Nettoyage final du workspace contrôlé."""

        try:
            self.reset_workspace()

        except Exception as exc:
            self.log(
                f"Workspace cleanup failed: {exc}",
                "ERROR",
            )

    def unload_models(self) -> None:
        """
        Décharge tous les modèles pour libérer la RAM.

        Utilise getattr() + isinstance() pour éviter les erreurs
        Pylance sur les attributs dynamiques de ModelManager.
        """
        if self._model_manager is None:
            return

        try:
            # --- Essayer d'abord la méthode publique unload_all() ---
            unload_all = getattr(
                self._model_manager,
                "unload_all",
                None,
            )

            if callable(unload_all):
                unload_all()
                self.log("Models unloaded (public API)", "INFO")
                return

            # --- Fallback : accès aux attributs privés ---
            registry = getattr(
                self._model_manager,
                "_registry",
                None,
            )

            if registry is None:
                self.log("No registry found", "DEBUG")
                return

            loader = getattr(
                self._model_manager,
                "_loader",
                None,
            )

            list_method = getattr(registry, "list", None)

            if not callable(list_method):
                self.log("No list() method on registry", "WARNING")
                return

            # ✅ Cast explicite pour Pylance
            names = list_method()

            if not isinstance(names, (list, tuple, set)):
                self.log("list() did not return a sequence", "WARNING")
                return

            for name in names:
                try:
                    get_entry = getattr(
                        registry,
                        "get_entry",
                        None,
                    )

                    if not callable(get_entry):
                        continue

                    entry = get_entry(name)

                    # ✅ Vérifier que entry est bien un dict
                    if not isinstance(entry, dict):
                        continue

                    # ✅ Vérifier que entry.get existe bien
                    instance = entry.get("instance")  # type: ignore[union-attr]

                    if instance is not None:
                        unload = getattr(
                            loader,
                            "unload",
                            None,
                        )

                        if callable(unload):
                            unload(entry, name)
                        else:
                            # ✅ Assignation sûre car entry est un dict
                            entry["instance"] = None  # type: ignore[index]

                except Exception:
                    pass

            import gc
            gc.collect()

            self.log("Models unloaded (fallback)", "INFO")

        except Exception as exc:
            self.log(
                f"Unload failed: {exc}",
                "WARNING",
            )

    # ======================================================================
    # FILE HELPERS
    # ======================================================================

    @staticmethod
    def read_file(path: Path) -> str:
        """Lit un fichier UTF-8."""

        if not path.exists():
            raise AssertionError(
                f"Expected file does not exist: {path}"
            )

        if not path.is_file():
            raise AssertionError(
                f"Expected a file, got: {path}"
            )

        return path.read_text(
            encoding="utf-8"
        )

    @staticmethod
    def assert_file_exists(path: Path) -> None:
        """Vérifie qu'un chemin existe."""

        if not path.exists():
            raise AssertionError(
                f"Expected path to exist: {path}"
            )

    @staticmethod
    def assert_file_not_exists(path: Path) -> None:
        """Vérifie qu'un chemin n'existe pas."""

        if path.exists():
            raise AssertionError(
                f"Expected path NOT to exist: {path}"
            )

    def assert_file_contains(
        self,
        path: Path,
        text: str,
    ) -> None:
        """Vérifie qu'un fichier contient un texte."""

        content = self.read_file(path)

        if text not in content:
            raise AssertionError(
                f"Expected {path} to contain "
                f"{text!r}.\n\n"
                f"Actual content:\n{content}"
            )

    def assert_file_not_contains(
        self,
        path: Path,
        text: str,
    ) -> None:
        """Vérifie qu'un fichier ne contient pas un texte."""

        content = self.read_file(path)

        if text in content:
            raise AssertionError(
                f"Expected {path} NOT to contain "
                f"{text!r}.\n\n"
                f"Actual content:\n{content}"
            )

    def assert_file_changed(
        self,
        path: Path,
        before: str,
    ) -> None:
        """Vérifie qu'un fichier a changé."""

        after = self.read_file(path)

        if before == after:
            raise AssertionError(
                f"{path} was expected to change "
                f"but remained identical."
            )

    # ======================================================================
    # AST
    # ======================================================================

    def parse_python(self, path: Path) -> ast.AST:
        """Parse un fichier Python."""

        content = self.read_file(path)

        try:
            return ast.parse(
                content,
                filename=str(path),
            )

        except SyntaxError as exc:
            raise AssertionError(
                f"Invalid Python syntax in "
                f"{path}: {exc}"
            ) from exc

    def get_function_names(
        self,
        path: Path,
    ) -> List[str]:
        """Retourne les noms des fonctions Python."""

        tree = self.parse_python(path)

        return [
            node.name
            for node in ast.walk(tree)
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
        ]

    def assert_function_exists(
        self,
        path: Path,
        name: str,
    ) -> None:
        """Vérifie qu'une fonction existe."""

        functions = self.get_function_names(path)

        if name not in functions:
            raise AssertionError(
                f"Function {name!r} not found "
                f"in {path}.\n"
                f"Functions found: {functions}"
            )

    def assert_function_not_exists(
        self,
        path: Path,
        name: str,
    ) -> None:
        """Vérifie qu'une fonction n'existe pas."""

        functions = self.get_function_names(path)

        if name in functions:
            raise AssertionError(
                f"Function {name!r} still exists "
                f"in {path}."
            )

    # ======================================================================
    # COMMAND EXECUTION
    # ======================================================================

    @staticmethod
    def _normalize_command_result(
        result: Any,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """Normalise un résultat de commande."""

        if result is None:
            return (
                False,
                "CommandRouter returned None",
                {
                    "error": (
                        "CommandRouter returned None"
                    ),
                },
            )

        if isinstance(result, bool):
            return (
                result,
                (
                    "Command executed successfully"
                    if result
                    else "Command returned failure"
                ),
                {},
            )

        if isinstance(result, dict):
            success = result.get(
                "success",
                result.get(
                    "ok",
                    False,
                ),
            )

            output = result.get(
                "output",
                result.get(
                    "message",
                    "",
                ),
            )

            error = result.get("error")

            metadata = result.get(
                "metadata",
                {},
            )

            if not isinstance(metadata, dict):
                metadata = {}

            if error:
                metadata = {
                    **metadata,
                    "error": str(error),
                }

            return (
                bool(success),
                str(output),
                metadata,
            )

        success = getattr(
            result,
            "success",
            None,
        )

        output = getattr(
            result,
            "output",
            None,
        )

        error = getattr(
            result,
            "error",
            None,
        )

        metadata = getattr(
            result,
            "metadata",
            None,
        )

        if success is not None:
            if not isinstance(metadata, dict):
                metadata = {}

            if error:
                metadata = {
                    **metadata,
                    "error": str(error),
                }

            if output is None:
                output_text = (
                    str(error)
                    if error
                    else ""
                )
            else:
                output_text = str(output)

            return (
                bool(success),
                output_text,
                metadata,
            )

        status = getattr(
            result,
            "status",
            None,
        )

        if status is not None:
            status_text = str(status).upper()

            success = status_text in {
                "OK",
                "SUCCESS",
                "PASS",
                "PASSED",
                "DONE",
            }

            return (
                success,
                str(result),
                {
                    "status": status_text,
                },
            )

        return (
            True,
            str(result),
            {},
        )

    async def run_command(
        self,
        command: str,
    ) -> Tuple[
        bool,
        str,
        Dict[str, Any],
    ]:
        """
        Exécute une commande directement via l'API ForgeCode.

        Utilise l'orchestrateur pour garantir la persistance du patch.

        Le ModelManager est créé une seule fois puis réutilisé
        pour éviter de recharger les modèles à chaque appel
        (sinon OOM sur les grosses suites de tests).
        """

        try:
            from agents.orchestrator.base import AgentOrchestrator
            from models.core.bootstrap import (
                load_models_from_config,
            )

            # 🆕 Charger le ModelManager UNE SEULE FOIS
            if self._model_manager is None:
                models_config = (
                    PROJECT_ROOT
                    / "config"
                    / "models.json"
                )

                self._model_manager = (
                    load_models_from_config(
                        models_config
                    )
                )

                if self._model_manager is None:
                    return (
                        False,
                        "Unable to load model manager "
                        "from configuration",
                        {
                            "error": (
                                "load_models_from_config() "
                                "returned None"
                            ),
                        },
                    )

            # 🆕 Réutiliser le ModelManager partagé
            orchestrator = AgentOrchestrator(
                model_manager=self._model_manager,
                workspace_root=str(WORKSPACE),
            )

            # Exécuter la commande via l'orchestrateur
            result = await orchestrator.handle(command)

            # 🆕 Libérer l'orchestrateur mais PAS le ModelManager
            # (les modèles restent chargés pour les tests suivants)
            del orchestrator

            import gc
            gc.collect()

            return self._normalize_command_result(
                result
            )

        except ImportError as exc:
            self.log(
                f"Import error: {exc}",
                "ERROR",
            )

            return (
                False,
                f"Import error: {exc}",
                {
                    "error": str(exc),
                    "exception_type": (
                        type(exc).__name__
                    ),
                },
            )

        except Exception as exc:
            self.log(
                f"Error executing "
                f"'{command}': {exc}",
                "ERROR",
            )

            return (
                False,
                str(exc),
                {
                    "error": str(exc),
                    "exception_type": (
                        type(exc).__name__
                    ),
                },
            )

    # ======================================================================
    # TEST EXECUTION
    # ======================================================================

    async def run_test(
        self,
        name: str,
        command: str,
        expected_success: bool = True,
        validator: Optional[
            Callable[[], None]
        ] = None,
    ) -> TestResult:
        """Exécute un test et valide son effet réel."""

        self.log(
            f"Running test: {name}"
        )

        if self.verbose:
            self.log(
                f"  Command: {command}",
                "DEBUG",
            )

        start = time.monotonic()

        success, output, metadata = (
            await self.run_command(command)
        )

        duration = (
            time.monotonic() - start
        )

        test_passed = (
            success == expected_success
        )

        error = None

        if not test_passed:
            if expected_success:
                error = (
                    "Expected success but got "
                    f"failure: {output[:500]}"
                )
            else:
                error = (
                    "Expected failure but got "
                    "success"
                )

        if (
            test_passed
            and validator is not None
        ):
            try:
                validator()

                metadata = {
                    **metadata,
                    "validated": True,
                }

            except AssertionError as exc:
                test_passed = False

                error = (
                    f"Validation failed: {exc}"
                )

                metadata = {
                    **metadata,
                    "validated": False,
                }

            except Exception as exc:
                test_passed = False

                error = (
                    "Validation error: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                )

                metadata = {
                    **metadata,
                    "validated": False,
                }

        result = TestResult(
            name=name,
            command=command,
            success=test_passed,
            output=(
                output[:500]
                + (
                    "..."
                    if len(output) > 500
                    else ""
                )
            ),
            error=error,
            duration=duration,
            metadata=metadata,
        )

        self.results.append(result)

        status = (
            "✅"
            if result.success
            else "❌"
        )

        self.log(
            f"{status} {name} "
            f"({duration:.2f}s)"
        )

        if result.error and self.verbose:
            self.log(
                result.error,
                "ERROR",
            )

        return result

    # ======================================================================
    # VALIDATORS
    # ======================================================================

    def validate_write_test_file(self) -> None:
        path = WORKSPACE / "test.txt"

        self.assert_file_exists(path)

        self.assert_file_contains(
            path,
            "Hello ForgeCode!",
        )

    def validate_append_test_file(self) -> None:
        path = WORKSPACE / "test.txt"

        self.assert_file_exists(path)

        self.assert_file_contains(
            path,
            "Hello ForgeCode!",
        )

        self.assert_file_contains(
            path,
            "This is a new line",
        )

    def validate_create_directory(self) -> None:
        directory = WORKSPACE / "src"
        main_file = directory / "main.py"

        self.assert_file_exists(directory)

        if not directory.is_dir():
            raise AssertionError(
                f"{directory} is not a directory"
            )

        self.assert_file_exists(main_file)

        if not main_file.is_file():
            raise AssertionError(
                f"{main_file} is not a file"
            )

    def validate_delete_test_file(self) -> None:
        self.assert_file_not_exists(
            WORKSPACE / "test.txt"
        )

    def validate_hello_exists(self) -> None:
        self.assert_file_exists(
            HELLO_FILE
        )

        self.assert_function_exists(
            HELLO_FILE,
            "greet",
        )

    def validate_rename_function(self) -> None:
        self.assert_file_exists(
            HELLO_FILE
        )

        self.assert_function_exists(
            HELLO_FILE,
            "say_hello",
        )

        self.assert_function_not_exists(
            HELLO_FILE,
            "greet",
        )

    def validate_fstring_edit(self) -> None:
        """
        Valide l'édition de la fonction greet avec f-string.

        NOTE : Le workspace est réinitialisé avant ce test,
        donc la fonction s'appelle toujours 'greet' au départ.
        """
        content = self.read_file(HELLO_FILE)

        # La fonction greet doit toujours exister
        self.assert_function_exists(
            HELLO_FILE,
            "greet",
        )

        # Vérifier que le body utilise f-string
        if 'f"' not in content and "f'" not in content:
            raise AssertionError(
                "Expected an f-string in greet()"
            )

        # Vérifier le point d'exclamation
        if "!" not in content:
            raise AssertionError(
                "Expected an exclamation point "
                "in the edited function"
            )

        # Vérifier que le body a bien changé
        # (l'ancien body utilisait la concaténation)
        if LEGACY_GREET_BODY in content:
            raise AssertionError(
                "Function body was not modified: "
                "still using string concatenation"
            )

    def validate_python_syntax(self) -> None:
        self.parse_python(
            HELLO_FILE
        )

    def validate_factorial_created(self) -> None:
        """
        Valide que le scénario factorial a bien créé
        les fichiers attendus.
        """
        factorial_file = WORKSPACE / "factorial.py"
        test_file = WORKSPACE / "test_factorial.py"

        self.assert_file_exists(factorial_file)
        self.assert_file_exists(test_file)

        # Vérifier que factorial.py contient une fonction
        self.assert_function_exists(
            factorial_file,
            "factorial",
        )

        # Vérifier que le code est syntaxiquement valide
        self.parse_python(factorial_file)
        self.parse_python(test_file)

    # ======================================================================
    # TEST DEFINITIONS
    # ======================================================================

    def get_tests(
        self,
    ) -> Dict[
        str,
        List[
            Tuple[str, str]
        ],
    ]:
        """Retourne toutes les catégories de tests."""

        return {
            "filesystem": [
                (
                    "Read hello.py",
                    "Read the file workspace/hello.py "
                    "and show its content",
                ),
                (
                    "Write test.txt",
                    "Write a new file workspace/test.txt "
                    'with the content "Hello ForgeCode!"',
                ),
                (
                    "Append to test.txt",
                    'Append "This is a new line" '
                    "to workspace/test.txt",
                ),
                (
                    "List files",
                    "List all files in the "
                    "workspace directory",
                ),
                (
                    "Search in files",
                    'Search for "greet" '
                    "in workspace/hello.py",
                ),
                (
                    "Create directory",
                    "Create a directory workspace/src "
                    "and a file "
                    "workspace/src/main.py",
                ),
                (
                    "Delete file",
                    "Delete workspace/test.txt",
                ),
                (
                    "Check file exists",
                    "Check if workspace/hello.py exists",
                ),
            ],
            "ast": [
                (
                    "Extract functions",
                    "Extract all functions "
                    "from workspace/hello.py",
                ),
                (
                    "Find symbol",
                    "Find symbol 'greet' "
                    "in the workspace",
                ),
                (
                    "Rename function",
                    "Rename function 'greet' "
                    "to 'say_hello' "
                    "in workspace/hello.py",
                ),
                (
                    "Map codebase",
                    "Map the codebase structure "
                    "of the workspace",
                ),
                (
                    "Edit function",
                    "Edit the greet function "
                    "in workspace/hello.py "
                    "to use f-string and add "
                    "an exclamation point",
                ),
            ],
            "patch": [
                (
                    "Generate patch",
                    "Generate a patch to change "
                    "the greet function "
                    "in workspace/hello.py "
                    "to use f-string",
                ),
                (
                    "Apply patch",
                    "Apply the patch "
                    "to workspace/hello.py",
                ),
            ],
            "project": [
                (
                    "Summarize project",
                    "Summarize the project structure "
                    "in the workspace",
                ),
                (
                    "Analyze dependencies",
                    "Analyze dependencies "
                    "in the workspace",
                ),
                (
                    "Generate architecture",
                    "Generate architecture diagram "
                    "of the workspace",
                ),
                (
                    "Find Python files",
                    "Find all Python files "
                    "in the workspace",
                ),
            ],
            "shell": [
                (
                    "Run ls",
                    "Run the command 'ls -la' "
                    "in the workspace",
                ),
                (
                    "List processes",
                    "List all running processes",
                ),
                (
                    "Check command safety",
                    "Check if command "
                    "'rm -rf /' "
                    "is safe to run",
                ),
                (
                    "Run Python",
                    'Run the command '
                    '\'python -c '
                    '"print(\\"Hello\\")"\'',
                ),
            ],
            "web": [
                (
                    "Search web",
                    'Search the web for '
                    '"Python best practices 2024"',
                ),
                (
                    "Scrape URL",
                    "Scrape the content from "
                    "https://docs.python.org/3/",
                ),
            ],
            "git": [
                (
                    "Git status",
                    "Show git status "
                    "of the workspace",
                ),
                (
                    "Git diff",
                    "Show git diff "
                    "of the workspace",
                ),
            ],
            "autonomous": [
                (
                    "Create factorial with tests",
                    "Create a Python function "
                    "that calculates factorial "
                    "with tests, then fix errors "
                    "if tests fail",
                ),
                (
                    "Improve greet function",
                    "Improve the greet function "
                    "in workspace/hello.py "
                    "to use f-string and add "
                    "an exclamation point",
                ),
            ],
            "system": [
                (
                    "Run tests",
                    "Run tests in the workspace",
                ),
                (
                    "Check pytest",
                    "Check if pytest is installed",
                ),
            ],
            "slash": [
                ("Help", "/help"),
                ("Files", "/files"),
                ("Context", "/context"),
                ("Models", "/models"),
                ("Memory", "/memory"),
                ("Plan", "/plan"),
                ("Clear", "/clear"),
            ],
        }

    # ======================================================================
    # CATEGORY
    # ======================================================================

    async def run_category(
        self,
        category: str,
    ) -> None:
        """Exécute une catégorie de manière isolée."""

        tests = self.get_tests()

        if category not in tests:
            available = ", ".join(
                tests.keys()
            )

            raise ValueError(
                f"Unknown test category "
                f"'{category}'. "
                f"Available: {available}"
            )

        print()
        print("=" * 60)
        print(
            f"🧪 Tests: {category}"
        )
        print("=" * 60)

        validators: Dict[
            str,
            Callable[[], None],
        ] = {
            "Write test.txt":
                self.validate_write_test_file,
            "Append to test.txt":
                self.validate_append_test_file,
            "Create directory":
                self.validate_create_directory,
            "Delete file":
                self.validate_delete_test_file,
            "Check file exists":
                self.validate_hello_exists,
            "Rename function":
                self.validate_rename_function,
            "Edit function":
                self.validate_fstring_edit,
            "Create factorial with tests":
                self.validate_factorial_created,
        }

        for name, command in tests[category]:

            # ----------------------------------------------------------
            # Workspace isolation
            # ----------------------------------------------------------

            if category in {
                "ast",
                "autonomous",
            }:
                self.reset_workspace()

            elif (
                category == "filesystem"
                and name not in {
                    "Append to test.txt",
                    "Delete file",
                }
            ):
                self.reset_workspace()

            elif (
                category == "patch"
                and name == "Generate patch"
            ):
                self.reset_workspace()

            # ----------------------------------------------------------
            # Prerequisites
            # ----------------------------------------------------------

            if name in {
                "Append to test.txt",
                "Delete file",
            }:
                test_file = WORKSPACE / "test.txt"

                if not test_file.exists():
                    test_file.write_text(
                        "Hello ForgeCode!\n",
                        encoding="utf-8",
                    )

            # ----------------------------------------------------------
            # Command
            # ----------------------------------------------------------

            full_command = (
                command
                if command.startswith("/")
                else f"/auto {command}"
            )

            validator = validators.get(name)

            if name == "Read hello.py":
                validator = (
                    lambda: self.assert_file_exists(
                        HELLO_FILE
                    )
                )

            elif name == "Search in files":
                validator = (
                    lambda: self.assert_file_contains(
                        HELLO_FILE,
                        "greet",
                    )
                )

            elif name == "Extract functions":
                validator = (
                    lambda: self.assert_function_exists(
                        HELLO_FILE,
                        "greet",
                    )
                )

            elif name == "Find symbol":
                validator = (
                    lambda: self.assert_function_exists(
                        HELLO_FILE,
                        "greet",
                    )
                )

            elif name == "Map codebase":
                validator = (
                    lambda: self.assert_file_exists(
                        HELLO_FILE
                    )
                )

            elif name == "Apply patch":
                before = self.read_file(
                    HELLO_FILE
                )

                def validate_patch(
                    before=before,
                ) -> None:
                    self.assert_file_changed(
                        HELLO_FILE,
                        before,
                    )

                    self.validate_python_syntax()

                validator = validate_patch

            await self.run_test(
                name=name,
                command=full_command,
                validator=validator,
            )

            # ----------------------------------------------------------
            # Cleanup mutations
            # ----------------------------------------------------------

            if category in {
                "ast",
                "autonomous",
            }:
                self.reset_workspace()

        self.reset_workspace()

    # ======================================================================
    # ALL TESTS
    # ======================================================================

    async def run_all_tests(
        self,
    ) -> Dict[str, Any]:
        """Exécute toute la suite."""

        self.log("=" * 60)
        self.log(
            "🚀 Starting ForgeCode Automated Tests"
        )
        self.log("=" * 60)

        try:
            for category in self.CATEGORIES:
                await self.run_category(
                    category
                )

                # 🆕 Libérer la RAM après chaque catégorie
                self.unload_models()

        finally:
            self.cleanup_workspace()
            self.unload_models()

        return self.generate_report()

    # ======================================================================
    # REPORT
    # ======================================================================

    def generate_report(
        self,
    ) -> Dict[str, Any]:
        """Génère et sauvegarde le rapport JSON."""

        total = len(self.results)

        passed = sum(
            result.success
            for result in self.results
        )

        failed = total - passed

        success_rate = (
            passed / total * 100
            if total
            else 0
        )

        report = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "success_rate": success_rate,
            "workspace": str(WORKSPACE),
            "fixture": str(HELLO_FIXTURE),
            "categories": list(
                self.CATEGORIES
            ),
            "results": [
                {
                    "name": result.name,
                    "command": result.command,
                    "success": result.success,
                    "duration": result.duration,
                    "output": result.output,
                    "error": result.error,
                    "metadata": result.metadata,
                }
                for result in self.results
            ],
            "failed_tests": [
                {
                    "name": result.name,
                    "command": result.command,
                    "error": result.error,
                    "output": result.output,
                }
                for result in self.results
                if not result.success
            ],
        }

        print()
        print("=" * 60)
        print("📊 Test Summary")
        print("=" * 60)
        print(f"Total: {total}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(
            f"📈 Success Rate: "
            f"{success_rate:.1f}%"
        )

        if failed:
            print()
            print("❌ Failed Tests:")

            for test in report["failed_tests"]:
                print(
                    f"  - {test['name']}: "
                    f"{test['error']}"
                )

        REPORT_FILE.write_text(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        print()
        print(
            f"📄 Report saved to: "
            f"{REPORT_FILE}"
        )

        return report


# ============================================================================
# MAIN
# ============================================================================

async def main() -> int:
    """Point d'entrée principal."""

    parser = argparse.ArgumentParser(
        description="ForgeCode Automated Tests"
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose output",
    )

    parser.add_argument(
        "--test",
        "-t",
        choices=[
            *ForgeCodeTester.CATEGORIES,
            "all",
        ],
        default="all",
        help="Test category to run",
    )

    args = parser.parse_args()

    tester = ForgeCodeTester(
        verbose=args.verbose
    )

    try:
        tester.prepare_workspace()

        if args.test == "all":
            report = await tester.run_all_tests()

        else:
            try:
                await tester.run_category(
                    args.test
                )

            finally:
                tester.cleanup_workspace()

            report = tester.generate_report()

        return (
            1
            if report["failed"] > 0
            else 0
        )

    except KeyboardInterrupt:
        print(
            "\n⚠️ Tests interrupted by user"
        )

        tester.cleanup_workspace()

        return 130

    except Exception as exc:
        print(
            f"\n❌ Fatal error: {exc}"
        )

        if args.verbose:
            import traceback

            traceback.print_exc()

        tester.cleanup_workspace()

        return 1


if __name__ == "__main__":
    sys.exit(
        asyncio.run(main())
    )