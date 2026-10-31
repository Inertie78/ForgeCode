# core/indexer/analyzer.py

"""ProjectAnalyzer — AST-based extraction of Python file structure.

Extracts, per Python file:

- module docstring
- imports (``import x`` and ``from x import y``)
- top-level functions (with args + type hints + docstring)
- classes (with bases + methods + docstring)

Non-Python files and ``SyntaxError`` files return ``None`` (with
an appropriate log level: ``debug`` for non-Python — expected — and
``warning`` for parse errors — anomalous).
"""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass

from forgecode.core.indexer.scanner import ScannedFile
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ─────────────────────────────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FunctionInfo:
    """A function signature extracted from the AST."""

    name: str
    lineno: int
    args: tuple[str, ...]
    returns: str | None
    docstring: str | None


@dataclass(frozen=True)
class ClassInfo:
    """A class definition extracted from the AST."""

    name: str
    lineno: int
    bases: tuple[str, ...]
    methods: tuple[FunctionInfo, ...]
    docstring: str | None


@dataclass(frozen=True)
class ImportInfo:
    """An import statement.

    - ``import x.y as z`` → ``module="x.y"``, ``names=()``, ``level=0``
    - ``from x import y, z`` → ``module="x"``, ``names=("y", "z")``, ``level=0``
    - ``from . import x`` → ``module="", names=("x",)``, ``level=1``
    - ``from .mod import x`` → ``module="mod", names=("x",)``, ``level=1``

    ``level`` is 0 for absolute imports and >0 for relative imports
    (``from . import ...``, ``from .. import ...``, etc.), mirroring
    ``ast.ImportFrom.level``. Preserved even though v1 does not
    resolve relative imports, so future resolutions do not need to
    re-parse source.
    """

    module: str
    names: tuple[str, ...]
    lineno: int
    level: int = 0


@dataclass(frozen=True)
class FileAnalysis:
    """Structural analysis of a single Python file."""

    path: str
    module_doc: str | None
    imports: tuple[ImportInfo, ...]
    functions: tuple[FunctionInfo, ...]
    classes: tuple[ClassInfo, ...]


# ─────────────────────────────────────────────────────────────────────
# Extraction helpers
# ─────────────────────────────────────────────────────────────────────

def _annotation_to_str(node: ast.expr | None) -> str | None:
    """Render an annotation node to source (``None`` if absent)."""
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover — defensive, ast.unparse is robust
        return None


def _arg_names(node: ast.arguments) -> tuple[str, ...]:
    """Return positional-only, positional-or-keyword and kw-only arg names."""
    names: list[str] = []
    names.extend(a.arg for a in node.posonlyargs)
    names.extend(a.arg for a in node.args)
    names.extend(a.arg for a in node.kwonlyargs)
    return tuple(names)


def _extract_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionInfo:
    return FunctionInfo(
        name=node.name,
        lineno=node.lineno,
        args=_arg_names(node.args),
        returns=_annotation_to_str(node.returns),
        docstring=ast.get_docstring(node),
    )


def _extract_class(node: ast.ClassDef) -> ClassInfo:
    methods = tuple(
        _extract_function(child)
        for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    bases = tuple(
        ast.unparse(b) for b in node.bases
    )
    return ClassInfo(
        name=node.name,
        lineno=node.lineno,
        bases=bases,
        methods=methods,
        docstring=ast.get_docstring(node),
    )


def _extract_import(node: ast.Import) -> tuple[ImportInfo, ...]:
    # ``import a, b.c as d`` → two ImportInfo entries, same lineno.
    return tuple(
        ImportInfo(
            module=alias.name,
            names=(),
            lineno=node.lineno,
        )
        for alias in node.names
    )


def _extract_from_import(node: ast.ImportFrom) -> ImportInfo:
    module = node.module or ""
    names = tuple(alias.name for alias in node.names)
    return ImportInfo(
        module=module,
        names=names,
        lineno=node.lineno,
        level=node.level,
    )


# ─────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────

class ProjectAnalyzer:
    """Extract structural information from Python source files."""

    def analyze_file(self, path: str, content: str) -> FileAnalysis | None:
        """Analyze a single file.

        Returns ``None`` for non-Python files and for files that
        cannot be parsed (``SyntaxError``).

        Args:
            path: POSIX-style path, stored verbatim in the result.
            content: Full file content as a string.
        """
        if os.path.splitext(path)[1].lower() != ".py":
            logger.debug("ProjectAnalyzer: skip non-Python %s", path)
            return None

        try:
            tree = ast.parse(content, filename=path)
        except SyntaxError as exc:
            logger.warning(
                "ProjectAnalyzer: SyntaxError in %s: %s",
                path,
                exc.msg,
            )
            return None

        module_doc = ast.get_docstring(tree)

        imports: list[ImportInfo] = []
        functions: list[FunctionInfo] = []
        classes: list[ClassInfo] = []

        for node in tree.body:  # only top-level
            if isinstance(node, ast.Import):
                imports.extend(_extract_import(node))
            elif isinstance(node, ast.ImportFrom):
                imports.append(_extract_from_import(node))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(_extract_function(node))
            elif isinstance(node, ast.ClassDef):
                classes.append(_extract_class(node))

        # Deterministic order.
        imports.sort(key=lambda i: i.lineno)
        functions.sort(key=lambda f: f.lineno)
        classes.sort(key=lambda c: c.lineno)

        return FileAnalysis(
            path=path,
            module_doc=module_doc,
            imports=tuple(imports),
            functions=tuple(functions),
            classes=tuple(classes),
        )

    def analyze_files(self, files: list[ScannedFile]) -> list[FileAnalysis]:
        """Analyze every Python file in ``files``.

        Non-Python files are silently skipped (the input may contain
        TypeScript/Rust/etc. — that is expected, not an error). Files
        with ``SyntaxError`` are skipped with a warning.
        """
        results: list[FileAnalysis] = []
        for scanned in files:
            try:
                with open(scanned.path, "r", encoding="utf-8") as fh:
                    content = fh.read()
            except OSError as exc:
                logger.warning(
                    "ProjectAnalyzer: cannot read %s: %s",
                    scanned.path,
                    exc,
                )
                continue

            analysis = self.analyze_file(scanned.path, content)
            if analysis is not None:
                results.append(analysis)

        logger.debug(
            "ProjectAnalyzer: analyzed %d file(s)", len(results),
        )
        return results


__all__ = [
    "ProjectAnalyzer",
    "FileAnalysis",
    "FunctionInfo",
    "ClassInfo",
    "ImportInfo",
]
