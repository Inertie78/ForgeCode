# core/context/summarizer/regex_extractor.py

"""Best-effort regex extraction, used when AST parsing fails.

Pure functions, no state. This is a safety net, not a full parser:
it extracts imports, class names, function names, and a module
docstring using simple line-anchored patterns. False negatives are
acceptable; the only hard requirement is "never crash".

Used when:
- `ast.parse` raises (SyntaxError, ValueError, MemoryError)
- content exceeds MAX_AST_BYTES (see ast_extractor)
"""

from __future__ import annotations

import re

from .models import ClassSummary, ContextSummary, FunctionSummary

_RE_IMPORT = re.compile(r"^\s*(?:import|from)\s+\S+", re.MULTILINE)
_RE_CLASS = re.compile(r"^class\s+(\w+)", re.MULTILINE)
_RE_DEF = re.compile(r"^def\s+(\w+)\s*\(", re.MULTILINE)
_RE_MODULE_DOC = re.compile(r'^\s*"""(.+?)"""', re.DOTALL)


def extract_regex(
    path: str,
    content: str,
    max_doc_chars: int,
) -> ContextSummary | None:
    """Best-effort regex extraction.

    Returns None if nothing at all was extracted, so the caller can
    distinguish "regex found something" from "regex found nothing"
    and fall through to a path-only summary.
    """
    imports = tuple(
        m.group(0).strip() for m in _RE_IMPORT.finditer(content)
    )
    classes = tuple(
        ClassSummary(name=m.group(1), methods=())
        for m in _RE_CLASS.finditer(content)
    )
    functions = tuple(
        FunctionSummary(name=m.group(1), signature="(...)")
        for m in _RE_DEF.finditer(content)
    )

    module_doc: str | None = None
    doc_match = _RE_MODULE_DOC.search(content)
    if doc_match:
        module_doc = _truncate(doc_match.group(1).strip(), max_doc_chars)

    if not (imports or classes or functions or module_doc):
        return None

    return ContextSummary(
        path=path,
        imports=imports,
        classes=classes,
        functions=functions,
        module_doc=module_doc,
    )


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
