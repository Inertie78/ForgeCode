# core/context/summarizer/ast_extractor.py

"""Deterministic AST extraction for Python source files.

Pure functions, no state, no configuration. This module is
responsible for turning source text into structural metadata
(imports, classes, functions, module docstring) and for rendering
function signatures manually.

Design:
- Never raise: any parse failure returns a ContextSummary with
  `fallback_reason="ast_failed"` and no structural data.
- Never exhaust memory: content above `MAX_AST_BYTES` is rejected
  before `ast.parse` is called (pathological inputs can kill the
  C parser).
- Manual signature rendering: `ast.unparse` on a synthetic
  FunctionDef is unreliable on Python 3.11 due to missing
  lineno/col_offset metadata.
"""

from __future__ import annotations

import ast

from .models import ClassSummary, ContextSummary, FunctionSummary

# Above this size, skip ast.parse entirely.
# Rationale: pathological inputs (e.g. huge whitespace-separated
# token streams) can exhaust memory in the C parser before Python
# gets a chance to react. 500 KB is well beyond any legitimate
# source file and far above any realistic LLM context budget.
MAX_AST_BYTES: int = 500_000


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def extract_ast(
    path: str,
    content: str,
    max_doc_chars: int,
) -> ContextSummary:
    """Parse `content` and extract structural metadata.

    Returns a `ContextSummary` with `fallback_reason="ast_failed"`
    if parsing fails OR if the content exceeds `MAX_AST_BYTES`.
    Never raises, never exhausts memory.
    """
    if len(content) > MAX_AST_BYTES:
        return ContextSummary(path=path, fallback_reason="ast_failed")

    try:
        tree = ast.parse(content, filename=path)
    except (SyntaxError, ValueError, TypeError, MemoryError):
        return ContextSummary(path=path, fallback_reason="ast_failed")

    try:
        return ContextSummary(
            path=path,
            imports=_extract_imports(tree),
            classes=_extract_classes(tree, max_doc_chars),
            functions=_extract_functions(tree, max_doc_chars),
            module_doc=_truncate(ast.get_docstring(tree), max_doc_chars),
            fallback_reason=None,
        )
    except Exception:  # noqa: BLE001 — defensive
        return ContextSummary(path=path, fallback_reason="ast_failed")


# ---------------------------------------------------------------------------
# Extraction helpers
# ---------------------------------------------------------------------------


def _extract_imports(tree: ast.AST) -> tuple[str, ...]:
    """Raw import lines, in source order.

    We reconstruct the line from names rather than using
    `ast.unparse`, so that aliases and dotted imports are preserved
    verbatim and the output is stable across Python versions.
    """
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = ", ".join(a.name for a in node.names)
            imports.append(f"import {names}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = ", ".join(a.name for a in node.names)
            imports.append(f"from {module} import {names}")
    return tuple(imports)


def _extract_classes(
    tree: ast.AST,
    max_doc_chars: int,
) -> tuple[ClassSummary, ...]:
    """Top-level classes with their public method names."""
    out: list[ClassSummary] = []
    for node in _top_level_body(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        methods: list[str] = []
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not item.name.startswith("_"):
                    methods.append(item.name)
        out.append(
            ClassSummary(
                name=node.name,
                methods=tuple(methods),
                doc=_truncate(ast.get_docstring(node), max_doc_chars),
            )
        )
    return tuple(out)


def _extract_functions(
    tree: ast.AST,
    max_doc_chars: int,
) -> tuple[FunctionSummary, ...]:
    """Top-level functions with their rendered signatures."""
    out: list[FunctionSummary] = []
    for node in _top_level_body(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(
                FunctionSummary(
                    name=node.name,
                    signature=render_signature(node),
                    doc=_truncate(ast.get_docstring(node), max_doc_chars),
                )
            )
    return tuple(out)


def _top_level_body(tree: ast.AST):
    """Iterate over top-level nodes, or nothing if not a Module."""
    return tree.body if isinstance(tree, ast.Module) else ()


# ---------------------------------------------------------------------------
# Signature rendering
# ---------------------------------------------------------------------------


def render_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Render the argument list and return annotation, manually.

    We deliberately do NOT use `ast.unparse` on a synthetic
    FunctionDef: the reconstructed node lacks the lineno/col_offset
    metadata that `ast.unparse` requires on Python 3.11, causing
    silent failures. Manual rendering is verbose but portable and
    explicit about what we support.

    Supported: positional, positional-only (before /), keyword-only
    (after *), *args, **kwargs, defaults, annotations.
    Not supported (rendered as "..."): complex default expressions
    or annotations that fail to unparse.
    """
    args = node.args
    parts: list[str] = []

    parts.extend(_render_positional_args(args))
    parts.extend(_render_varargs(args))
    parts.extend(_render_kwonly_args(args))
    parts.extend(_render_kwargs(args))

    signature = "(" + ", ".join(parts) + ")"
    return _append_return(signature, node)


def _render_positional_args(args: ast.arguments) -> list[str]:
    """Render positional-only + positional args, with defaults.

    Inserts a '/' separator after the last positional-only arg when
    `posonlyargs` is non-empty, matching PEP 570 syntax.
    """
    posonly = list(args.posonlyargs)
    positional = list(args.args)
    defaults = list(args.defaults)

    all_positional = posonly + positional
    num_defaults = len(defaults)
    num_positional = len(all_positional)
    first_default_idx = num_positional - num_defaults

    parts: list[str] = []
    for idx, arg in enumerate(all_positional):
        rendered = _render_arg(arg)
        if idx >= first_default_idx:
            default = defaults[idx - first_default_idx]
            rendered_default = _try_unparse(default)
            rendered += (
                "=..." if rendered_default is None
                else f"={rendered_default}"
            )
        parts.append(rendered)

        # Insert '/' after the last positional-only arg
        if posonly and idx == len(posonly) - 1:
            parts.append("/")

    return parts


def _render_varargs(args: ast.arguments) -> list[str]:
    """Render *args, or a bare '*' if there are keyword-only args.

    The bare '*' separator is required when keyword-only arguments
    exist but there is no *args (PEP 3102).
    """
    if args.vararg is not None:
        return ["*" + _render_arg(args.vararg)]
    if args.kwonlyargs:
        return ["*"]
    return []


def _render_kwonly_args(args: ast.arguments) -> list[str]:
    """Render keyword-only args (with defaults) after the '*'."""
    parts: list[str] = []
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        rendered = _render_arg(arg)
        if default is not None:
            rendered_default = _try_unparse(default)
            rendered += (
                "=..." if rendered_default is None
                else f"={rendered_default}"
            )
        parts.append(rendered)
    return parts


def _render_kwargs(args: ast.arguments) -> list[str]:
    """Render **kwargs if present."""
    if args.kwarg is None:
        return []
    return ["**" + _render_arg(args.kwarg)]


def _append_return(
    signature: str,
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> str:
    """Append ' -> X' to `signature` if the function is annotated."""
    if node.returns is None:
        return signature
    rendered = _try_unparse(node.returns)
    if rendered is None:
        return signature
    return f"{signature} -> {rendered}"


def _render_arg(arg: ast.arg) -> str:
    """Render a single argument: name, or name: annotation."""
    if arg.annotation is not None:
        rendered = _try_unparse(arg.annotation)
        if rendered is not None:
            return f"{arg.arg}: {rendered}"
    return arg.arg


def _try_unparse(node: ast.AST) -> str | None:
    """Best-effort ast.unparse, returns None on failure.

    Used for default values and annotations only — single
    expressions that unparse cleanly in practice.
    """
    try:
        return ast.unparse(node)
    except Exception:  # noqa: BLE001 — defensive
        return None


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------


def _truncate(value: str | None, limit: int) -> str | None:
    """Truncate a docstring to `limit`, with an ellipsis."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"
