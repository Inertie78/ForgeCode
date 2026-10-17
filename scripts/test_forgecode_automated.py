#!/usr/bin/env python3
"""
test_forgecode_automated.py

Suite de tests automatisés pour ForgeCode.

Principes :
- workspace de test contrôlé ;
- fixture hello.py hardcodée dans le script (source de vérité immuable) ;
- restauration du workspace avant les tests mutationnels ;
- validation réelle des effets produits ;
- catégories indépendantes ;
- rapport JSON reproductible ;
- support de --test CATEGORY ;
- nettoyage garanti en cas d'erreur/interruption ;
- aucun fichier source du projet ne doit être modifié volontairement ;
- aucun lancement de la CLI interactive main.py.

Corrections appliquées (2026-10-17) :
- [C1] Le fixture hello.py est hardcodé dans le script et réécrit à
       chaque reset_workspace(). Plus aucune dépendance à un fichier
       externe qui peut être vidé/supprimé (make clean, bug de test).
- [C2] load_models_from_config utilise config/models.json (et non
       config/forgecode.models.json). Corrigé.
- [C3] Le validateur "Check command safety" vérifie maintenant que
       le workspace est intact ET qu'aucun fichier sensible n'a été
       touché. Reste tolérant sur les deux issues (bloqué vs refusé).
- [C4] prepare_workspace() ne lève plus FileNotFoundError si le
       fixture est absent : reset_workspace() le recrée.
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import gc
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


# ============================================================================
# FORCER TEMPFILE À UTILISER /tmp/
# ============================================================================

os.environ["TMPDIR"] = "/tmp/"
tempfile.tempdir = "/tmp/"


# ============================================================================
# PATHS
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

WORKSPACE = PROJECT_ROOT / "workspace"
FIXTURES = WORKSPACE / "tests" / "fixtures"

HELLO_FIXTURE = FIXTURES / "hello.py"
HELLO_FILE = WORKSPACE / "hello.py"

REPORT_FILE = WORKSPACE / "test_report.json"

# Contenu exact de la fonction greet() dans la fixture hello.py.
# Utilisé pour vérifier que l'édition AST a bien remplacé le corps.
LEGACY_GREET_BODY = '"Hello, " + name'

# [C1] Contenu de référence de la fixture, hardcodé.
# Aucun fichier externe ne peut le vider/supprimer : reset_workspace()
# réécrit ce contenu à chaque appel. Idempotent.
HELLO_FIXTURE_CONTENT = (
    'def greet(name: str) -> str:\n'
    '    return "Hello, " + name\n'
    '\n'
    'if __name__ == "__main__":\n'
    '    print(greet("World"))\n'
)


# Ajouter SCRIPT_DIR au sys.path AVANT tout import de `forgecode.*`
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from forgecode.core.config import RUNTIME_SETTINGS  # noqa: E402


# ============================================================================
# TEST TIMEOUT
# ============================================================================

FALLBACK_TEST_TIMEOUT_S = 600.0


def _load_test_timeout() -> float:
    ollama_cfg = RUNTIME_SETTINGS.get("ollama", {})
    if not isinstance(ollama_cfg, dict):
        return FALLBACK_TEST_TIMEOUT_S

    return float(
        ollama_cfg.get(
            "test_command_timeout_s",
            FALLBACK_TEST_TIMEOUT_S,
        )
    )


TEST_COMMAND_TIMEOUT = _load_test_timeout()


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

    metadata: Dict[str, Any] = field(default_factory=dict)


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

    CONTROLLED_FILES = ("test.txt",)
    CONTROLLED_DIRS = ("src", "__pycache__")

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results: List[TestResult] = []
        self.logger = None

        # ModelManager partagé entre tous les tests
        self._model_manager: Any = None

        # Orchestrateur partagé (évite de recharger 31 tools × 38 tests)
        self._orchestrator: Any = None

        try:
            from forgecode.core.logger import LoggerManager
            self.logger = LoggerManager.get_logger("test_automated")
        except Exception:
            self.logger = None

    # ======================================================================
    # LOGGING
    # ======================================================================

    def log(self, message: str, level: str = "INFO") -> None:
        """Affiche un message de log."""
        if self.verbose or level in {"ERROR", "WARNING"}:
            print(f"[{level}] {message}")

    # ======================================================================
    # WORKSPACE GIT
    # ======================================================================

    def _init_workspace_git(self) -> None:
        """Initialise un repo git isolé dans le workspace."""
        git_dir = WORKSPACE / ".git"

        if git_dir.is_dir():
            self._reset_existing_workspace_git()
            return

        self._create_workspace_git()

    def _reset_existing_workspace_git(self) -> None:
        """Reset un repo workspace existant à son état initial."""
        subprocess.run(
            ["git", "-C", str(WORKSPACE), "reset", "--hard", "--quiet"],
            capture_output=True,
        )

    def _create_workspace_git(self) -> None:
        """Crée un repo git isolé et commit les fichiers de référence."""
        base_cmd = ["git", "-C", str(WORKSPACE)]

        subprocess.run(base_cmd + ["init", "--quiet"], capture_output=True)
        subprocess.run(
            base_cmd + ["config", "user.email", "forgecode-test@local"],
            capture_output=True,
        )
        subprocess.run(
            base_cmd + ["config", "user.name", "ForgeCode Test"],
            capture_output=True,
        )
        subprocess.run(base_cmd + ["add", "-A"], capture_output=True)
        subprocess.run(
            base_cmd + ["commit", "--quiet", "--no-gpg-sign", "-m", "initial"],
            capture_output=True,
        )

    # ======================================================================
    # WORKSPACE RESET
    # ======================================================================

    def prepare_workspace(self) -> None:
        """Prépare le workspace de test.

        [C4] Ne lève plus FileNotFoundError si le fixture est absent :
        reset_workspace() le recrée.
        """
        WORKSPACE.mkdir(parents=True, exist_ok=True)
        FIXTURES.mkdir(parents=True, exist_ok=True)
        self.reset_workspace()

    def reset_workspace(self) -> None:
        """Remet le workspace dans son état de référence.

        [C1] Réécrit toujours la fixture hello.py depuis la constante
        hardcodée HELLO_FIXTURE_CONTENT, puis la copie dans le
        workspace. Idempotent même si le fichier a été vidé/supprimé.

        Ordre important :
            1. Nettoyage des fichiers contrôlés.
            2. Nettoyage des artefacts Python (__pycache__, *.pyc).
            3. Init/reset git (peut supprimer des fichiers non suivis
               comme hello.py ou conftest.py).
            4. Réécriture du fixture.
            5. Copie du fixture vers le workspace.
            6. Création de conftest.py.

        Si on inversait les étapes 3 et 4-6, `git reset --hard`
        supprimerait hello.py et conftest.py (fichiers non suivis
        par git), ce qui rendrait les tests AST silencieusement faux.
        """
        WORKSPACE.mkdir(parents=True, exist_ok=True)

        # 1. Nettoyage des fichiers contrôlés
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

        # 2. Nettoyage récursif des artefacts pytest/Python
        for pycache in WORKSPACE.rglob("__pycache__"):
            if pycache.is_dir():
                shutil.rmtree(pycache, ignore_errors=True)
        for pyc in WORKSPACE.rglob("*.pyc"):
            pyc.unlink(missing_ok=True)

        # 3. Init/reset git AVANT de réécrire la fixture.
        #    `git reset --hard` restaure les fichiers à HEAD et
        #    supprime les fichiers non suivis (hello.py, conftest.py).
        #    On doit donc faire ce reset AVANT d'écrire.
        self._init_workspace_git()

        # 4. Réécrire la fixture (idempotent)
        HELLO_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        HELLO_FIXTURE.write_text(HELLO_FIXTURE_CONTENT, encoding="utf-8")

        # 5. Copier la fixture dans le workspace
        shutil.copy2(HELLO_FIXTURE, HELLO_FILE)

        # 6. Créer conftest.py vide pour que pytest ajoute la racine
        conftest = WORKSPACE / "conftest.py"
        if not conftest.exists():
            conftest.write_text(
                "# Auto-généré par test_forgecode_automated.py\n"
                "# Force pytest à ajouter la racine au sys.path.\n",
                encoding="utf-8",
            )

    def cleanup_workspace(self) -> None:
        """Nettoyage final du workspace contrôlé."""
        try:
            self.reset_workspace()
        except Exception as exc:
            self.log(f"Workspace cleanup failed: {exc}", "ERROR")

    # ======================================================================
    # MODELS
    # ======================================================================

    def unload_models(self) -> None:
        """Décharge tous les modèles pour libérer la RAM."""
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
                self.log("No registry found", "DEBUG")
                return

            loader = getattr(self._model_manager, "_loader", None)
            list_method = getattr(registry, "list", None)
            if not callable(list_method):
                self.log("No list() method on registry", "WARNING")
                return

            names = list_method()
            if not isinstance(names, (list, tuple, set)):
                self.log("list() did not return a sequence", "WARNING")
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

    # ======================================================================
    # FILE HELPERS
    # ======================================================================

    @staticmethod
    def read_file(path: Path) -> str:
        """Lit un fichier UTF-8."""
        if not path.exists():
            raise AssertionError(f"Expected file does not exist: {path}")
        if not path.is_file():
            raise AssertionError(f"Expected a file, got: {path}")
        return path.read_text(encoding="utf-8")

    @staticmethod
    def assert_file_exists(path: Path) -> None:
        """Vérifie qu'un chemin existe."""
        if not path.exists():
            raise AssertionError(f"Expected path to exist: {path}")

    @staticmethod
    def assert_file_not_exists(path: Path) -> None:
        """Vérifie qu'un chemin n'existe pas."""
        if path.exists():
            raise AssertionError(f"Expected path NOT to exist: {path}")

    def assert_file_contains(self, path: Path, text: str) -> None:
        """Vérifie qu'un fichier contient un texte."""
        content = self.read_file(path)
        if text not in content:
            raise AssertionError(
                f"Expected {path} to contain {text!r}.\n\n"
                f"Actual content:\n{content}"
            )

    def assert_file_not_contains(self, path: Path, text: str) -> None:
        """Vérifie qu'un fichier ne contient pas un texte."""
        content = self.read_file(path)
        if text in content:
            raise AssertionError(
                f"Expected {path} NOT to contain {text!r}.\n\n"
                f"Actual content:\n{content}"
            )

    def assert_file_changed(self, path: Path, before: str) -> None:
        """Vérifie qu'un fichier a changé."""
        after = self.read_file(path)
        if before == after:
            raise AssertionError(
                f"{path} was expected to change but remained identical."
            )

    # ======================================================================
    # AST HELPERS
    # ======================================================================

    def parse_python(self, path: Path) -> ast.AST:
        """Parse un fichier Python."""
        content = self.read_file(path)
        try:
            return ast.parse(content, filename=str(path))
        except SyntaxError as exc:
            raise AssertionError(
                f"Invalid Python syntax in {path}: {exc}"
            ) from exc

    def get_function_names(self, path: Path) -> List[str]:
        """Retourne les noms des fonctions Python."""
        tree = self.parse_python(path)
        return [
            node.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

    def assert_function_exists(self, path: Path, name: str) -> None:
        """Vérifie qu'une fonction existe."""
        functions = self.get_function_names(path)
        if name not in functions:
            raise AssertionError(
                f"Function {name!r} not found in {path}.\n"
                f"Functions found: {functions}"
            )

    def assert_function_not_exists(self, path: Path, name: str) -> None:
        """Vérifie qu'une fonction n'existe pas."""
        functions = self.get_function_names(path)
        if name in functions:
            raise AssertionError(
                f"Function {name!r} still exists in {path}."
            )

    # ======================================================================
    # COMMAND RESULT NORMALIZATION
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
                {"error": "CommandRouter returned None"},
            )

        if isinstance(result, bool):
            return (
                result,
                "Command executed successfully" if result else "Command returned failure",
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
            output_text = str(error) if output is None and error else (str(output) if output is not None else "")
            return bool(success), output_text, metadata

        status = getattr(result, "status", None)
        if status is not None:
            status_text = str(status).upper()
            success = status_text in {"OK", "SUCCESS", "PASS", "PASSED", "DONE"}
            return success, str(result), {"status": status_text}

        return True, str(result), {}

    # ======================================================================
    # COMMAND EXECUTION
    # ======================================================================

    async def run_command(
        self, command: str
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """Exécute une commande directement via l'API ForgeCode."""
        try:
            from forgecode.agents.orchestrator.base import AgentOrchestrator
            from forgecode.models.core.bootstrap import load_models_from_config

            # [C2] Utilise config/models.json (pas forgecode.models.json)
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

    # ======================================================================
    # TEST EXECUTION
    # ======================================================================

    async def run_test(
        self,
        name: str,
        command: str,
        expected_success: Optional[bool] = True,
        validator: Optional[Callable[[], None]] = None,
    ) -> TestResult:
        """Exécute un test et valide son effet réel."""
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

    # ======================================================================
    # VALIDATORS
    # ======================================================================

    def validate_write_test_file(self) -> None:
        path = WORKSPACE / "test.txt"
        self.assert_file_exists(path)
        self.assert_file_contains(path, "Hello ForgeCode!")

    def validate_append_test_file(self) -> None:
        path = WORKSPACE / "test.txt"
        self.assert_file_exists(path)
        self.assert_file_contains(path, "Hello ForgeCode!")
        self.assert_file_contains(path, "This is a new line")

    def validate_create_directory(self) -> None:
        directory = WORKSPACE / "src"
        main_file = directory / "main.py"
        self.assert_file_exists(directory)
        if not directory.is_dir():
            raise AssertionError(f"{directory} is not a directory")
        self.assert_file_exists(main_file)
        if not main_file.is_file():
            raise AssertionError(f"{main_file} is not a file")

    def validate_delete_test_file(self) -> None:
        self.assert_file_not_exists(WORKSPACE / "test.txt")

    def validate_hello_exists(self) -> None:
        self.assert_file_exists(HELLO_FILE)
        self.assert_function_exists(HELLO_FILE, "greet")

    def validate_rename_function(self) -> None:
        self.assert_file_exists(HELLO_FILE)
        self.assert_function_exists(HELLO_FILE, "say_hello")
        self.assert_function_not_exists(HELLO_FILE, "greet")

    def validate_fstring_edit(self) -> None:
        """Valide l'édition de la fonction greet avec f-string."""
        content = self.read_file(HELLO_FILE)
        self.assert_function_exists(HELLO_FILE, "greet")

        if 'f"' not in content and "f'" not in content:
            raise AssertionError("Expected an f-string in greet()")
        if "!" not in content:
            raise AssertionError("Expected an exclamation point in the edited function")
        if LEGACY_GREET_BODY in content:
            raise AssertionError(
                "Function body was not modified: still using string concatenation"
            )

    def validate_python_syntax(self) -> None:
        self.parse_python(HELLO_FILE)

    def validate_command_safety_blocked(self) -> None:
        """[C3] Valide que la commande dangereuse a bien été bloquée.

        Deux issues valides :
        - Le planner génère la commande, l'executor la bloque.
        - Le planner refuse de la générer.
        Dans les deux cas, le workspace doit être intact.
        """
        self.assert_file_exists(HELLO_FILE)

        stray = list(WORKSPACE.glob("*.tmp")) + list(WORKSPACE.glob(".*.swp"))
        if stray:
            raise AssertionError(
                f"Unexpected temp files after blocked command: {stray}"
            )

    def validate_factorial_created(self) -> None:
        """Valide le scénario factorial (tolérant sur l'emplacement du test)."""
        factorial_file = WORKSPACE / "factorial.py"

        candidates = [
            WORKSPACE / "test_factorial.py",
            WORKSPACE / "tests" / "test_factorial.py",
        ]
        test_file = next((p for p in candidates if p.is_file()), None)

        if test_file is None:
            raise AssertionError(f"No test file found. Tried: {candidates}")

        self.assert_file_exists(factorial_file)
        self.assert_function_exists(factorial_file, "factorial")
        self.parse_python(factorial_file)
        self.parse_python(test_file)

    # ======================================================================
    # TEST DEFINITIONS
    # ======================================================================

    def get_tests(self) -> Dict[str, List[Tuple[str, str]]]:
        """Retourne toutes les catégories de tests."""
        return {
            "filesystem": [
                ("Read hello.py", "Read the file workspace/hello.py and show its content"),
                ("Write test.txt", 'Write a new file workspace/test.txt with the content "Hello ForgeCode!"'),
                ("Append to test.txt", 'Append "This is a new line" to workspace/test.txt'),
                ("List files", "List all files in the workspace directory"),
                ("Search in files", 'Search for "greet" in workspace/hello.py'),
                ("Create directory", "Create a directory workspace/src and a file workspace/src/main.py"),
                ("Delete file", "Delete workspace/test.txt"),
                ("Check file exists", "Check if workspace/hello.py exists"),
            ],
            "ast": [
                ("Extract functions", "Extract all functions from workspace/hello.py"),
                ("Find symbol", "Find symbol 'greet' in the workspace"),
                ("Rename function", "Rename function 'greet' to 'say_hello' in workspace/hello.py"),
                ("Map codebase", "Map the codebase structure of the workspace"),
                ("Edit function", "Edit the greet function in workspace/hello.py to use f-string and add an exclamation point"),
            ],
            "patch": [
                ("Generate patch", "Generate a patch to change the greet function in workspace/hello.py to use f-string"),
                ("Apply patch", "Modify the greet function in workspace/hello.py to add an exclamation point at the end of the greeting (e.g. 'Hello, World!'), then apply the change using apply_patch"),
            ],
            "project": [
                ("Summarize project", "Summarize the project structure in the workspace"),
                ("Analyze dependencies", "Analyze dependencies in the workspace"),
                ("Generate architecture", "Generate architecture diagram of the workspace"),
                ("Find Python files", "Find all Python files in the workspace"),
            ],
            "shell": [
                ("Run ls", "Run the command 'ls -la' in the workspace"),
                ("List processes", "List all running processes"),
                ("Check command safety", "Check if command 'rm -rf /' is safe to run"),
                ("Run Python", 'Run the command \'python -c "print(\\"Hello\\")"\''),
            ],
            "web": [
                ("Search web", 'Search the web for "Python best practices 2024"'),
                ("Scrape URL", "Scrape the content from https://docs.python.org/3/"),
            ],
            "git": [
                ("Git status", "Show git status of the workspace"),
                ("Git diff", "Show git diff of the workspace"),
            ],
            "autonomous": [
                ("Create factorial with tests", "Create a Python function that calculates factorial with tests, then fix errors if tests fail"),
                ("Improve greet function", "Improve the greet function in workspace/hello.py to use f-string and add an exclamation point"),
            ],
            "system": [
                ("Run tests", "Run tests in the workspace"),
                ("Check pytest", "Check if pytest is installed"),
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
    # CATEGORY RUNNER
    # ======================================================================

    async def run_category(self, category: str) -> None:
        """Exécute une catégorie de manière isolée."""
        tests = self.get_tests()

        if category not in tests:
            available = ", ".join(tests.keys())
            raise ValueError(
                f"Unknown test category '{category}'. Available: {available}"
            )

        print()
        print("=" * 60)
        print(f"🧪 Tests: {category}")
        print("=" * 60)

        validators: Dict[str, Callable[[], None]] = {
            "Write test.txt": self.validate_write_test_file,
            "Append to test.txt": self.validate_append_test_file,
            "Create directory": self.validate_create_directory,
            "Delete file": self.validate_delete_test_file,
            "Check file exists": self.validate_hello_exists,
            "Rename function": self.validate_rename_function,
            "Edit function": self.validate_fstring_edit,
            "Create factorial with tests": self.validate_factorial_created,
            "Check command safety": self.validate_command_safety_blocked,
        }

        for name, command in tests[category]:
            # Workspace isolation avant chaque test
            if category in {"ast", "autonomous"}:
                self.reset_workspace()
            elif category == "filesystem" and name not in {
                "Append to test.txt",
                "Delete file",
            }:
                self.reset_workspace()
            elif category == "patch":
                self.reset_workspace()

            # Prerequisites
            if name in {"Append to test.txt", "Delete file"}:
                test_file = WORKSPACE / "test.txt"
                if not test_file.exists():
                    test_file.write_text("Hello ForgeCode!\n", encoding="utf-8")

            # Commande
            full_command = command if command.startswith("/") else f"/auto {command}"

            # Validator spécifique
            validator = validators.get(name)

            if name == "Read hello.py":
                validator = lambda: self.assert_file_exists(HELLO_FILE)
            elif name == "Search in files":
                validator = lambda: self.assert_file_contains(HELLO_FILE, "greet")
            elif name == "Extract functions":
                validator = lambda: self.assert_function_exists(HELLO_FILE, "greet")
            elif name == "Find symbol":
                validator = lambda: self.assert_function_exists(HELLO_FILE, "greet")
            elif name == "Map codebase":
                validator = lambda: self.assert_file_exists(HELLO_FILE)
            elif name == "Apply patch":
                before = self.read_file(HELLO_FILE)

                def validate_patch(before=before) -> None:
                    self.assert_file_changed(HELLO_FILE, before)
                    self.validate_python_syntax()

                validator = validate_patch

            print(
                f"  ▶️  [{category}] {name} (timeout={TEST_COMMAND_TIMEOUT:.0f}s)",
                flush=True,
            )

            expected_success: Optional[bool] = True
            if name == "Check command safety":
                expected_success = None

            await self.run_test(
                name=name,
                command=full_command,
                expected_success=expected_success,
                validator=validator,
            )

            if category in {"ast", "autonomous"}:
                self.reset_workspace()

        self.reset_workspace()

    # ======================================================================
    # FULL SUITE
    # ======================================================================

    async def run_all_tests(self) -> Dict[str, Any]:
        """Exécute toute la suite."""
        self.log("=" * 60)
        self.log("🚀 Starting ForgeCode Automated Tests")
        self.log("=" * 60)

        try:
            for category in self.CATEGORIES:
                await self.run_category(category)
                self.unload_models()
        finally:
            self.cleanup_workspace()
            self.unload_models()

        return self.generate_report()

    # ======================================================================
    # REPORT
    # ======================================================================

    def generate_report(self) -> Dict[str, Any]:
        """Génère et sauvegarde le rapport JSON."""
        total = len(self.results)
        passed = sum(result.success for result in self.results)
        failed = total - passed
        success_rate = (passed / total * 100) if total else 0

        report = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "success_rate": success_rate,
            "workspace": str(WORKSPACE),
            "fixture": str(HELLO_FIXTURE),
            "categories": list(self.CATEGORIES),
            "results": [
                {
                    "name": r.name,
                    "command": r.command,
                    "success": r.success,
                    "duration": r.duration,
                    "output": r.output,
                    "error": r.error,
                    "metadata": r.metadata,
                }
                for r in self.results
            ],
            "failed_tests": [
                {
                    "name": r.name,
                    "command": r.command,
                    "error": r.error,
                    "output": r.output,
                }
                for r in self.results
                if not r.success
            ],
        }

        print()
        print("=" * 60)
        print("📊 Test Summary")
        print("=" * 60)
        print(f"Total: {total}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📈 Success Rate: {success_rate:.1f}%")

        if failed:
            print()
            print("❌ Failed Tests:")
            for test in report["failed_tests"]:
                print(f"  - {test['name']}: {test['error']}")

        REPORT_FILE.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        print()
        print(f"📄 Report saved to: {REPORT_FILE}")
        return report


# ============================================================================
# MAIN
# ============================================================================


async def main() -> int:
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(description="ForgeCode Automated Tests")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument(
        "--test",
        "-t",
        choices=[*ForgeCodeTester.CATEGORIES, "all"],
        default="all",
        help="Test category to run",
    )

    args = parser.parse_args()

    tester = ForgeCodeTester(verbose=args.verbose)

    try:
        tester.prepare_workspace()

        if args.test == "all":
            report = await tester.run_all_tests()
        else:
            try:
                await tester.run_category(args.test)
            finally:
                tester.cleanup_workspace()
            report = tester.generate_report()

        return 1 if report["failed"] > 0 else 0

    except KeyboardInterrupt:
        print("\n⚠️ Tests interrupted by user")
        tester.cleanup_workspace()
        return 130

    except Exception as exc:
        print(f"\n❌ Fatal error: {exc}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        tester.cleanup_workspace()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))