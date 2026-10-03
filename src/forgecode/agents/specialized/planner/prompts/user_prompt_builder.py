# agents/specialized/planner/prompts/user_prompt_builder.py

"""
Construction du prompt utilisateur pour le planner.

Responsabilité unique : assembler le prompt complet envoyé
au LLM, contenant :
    - la demande utilisateur
    - les fichiers disponibles
    - l'historique des échecs
    - les règles de sélection d'outils
    - des exemples

Découpage :
    - build_user_prompt       : point d'entrée
    - _build_header           : demande + fichiers
    - _build_rules            : règles critiques
    - _build_tool_rules       : sélection d'outils
    - _build_examples         : exemples de steps
    - _build_footer           : instructions finales
"""

from __future__ import annotations

from typing import Any

from ..context.failure_history import build_failure_history


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_user_prompt(
    user_input: str,
    context_snippet: str,
    ctx: Any,
    logger: Any,
) -> str:
    """
    Construit le prompt utilisateur du planner.

    Args:
        user_input: Demande utilisateur
        context_snippet: Fichiers pertinents formatés
        ctx: AgentContext (peut être None)
        logger: Logger pour debug

    Returns:
        Prompt complet formaté
    """
    logger.debug("_build_user_prompt CALLED")

    failure_history = _build_failure_history_safe(ctx, logger)

    parts = [
        _build_header(user_input, context_snippet, failure_history),
        _build_critical_rules(),
        _build_tool_rules(),
        _build_examples(),
        _build_footer(),
    ]

    return "".join(parts)


# ---------------------------------------------------------------------------
# HELPERS - FAILURE HISTORY
# ---------------------------------------------------------------------------

def _build_failure_history_safe(
    ctx: Any,
    logger: Any,
) -> str:
    """Construit l'historique des échecs avec gestion d'erreur."""
    if ctx is None:
        return ""

    failure_history = build_failure_history(ctx, logger)

    logger.debug(
        "🔧 failure_history length: %d",
        len(failure_history),
    )
    logger.debug(
        "🔧 failure_history: %s",
        failure_history[:200] if failure_history else "EMPTY",
    )

    return failure_history


# ---------------------------------------------------------------------------
# HELPERS - HEADER
# ---------------------------------------------------------------------------

def _build_header(
    user_input: str,
    context_snippet: str,
    failure_history: str,
) -> str:
    """Construit l'en-tête du prompt."""
    return (
        f"User request: {user_input}\n\n"
        "Available files:\n"
        f"{context_snippet}\n"
        f"{failure_history}\n\n"
        "Create a plan with 'goal' and 'steps'.\n\n"
    )


# ---------------------------------------------------------------------------
# HELPERS - CRITICAL RULES
# ---------------------------------------------------------------------------

def _build_critical_rules() -> str:
    """Construit les règles critiques."""
    return (
        "CRITICAL RULES:\n"
        "1. NEVER use both 'write_file' AND "
        "'generate_patch_from_instructions' on the same file.\n"
        "2. Choose ONE method per file:\n"
        "   - Use 'write_file' ONLY for CREATING new files "
        "or COMPLETELY REPLACING existing content.\n"
        "   - Use 'apply_patch' ONLY when a UNIFIED DIFF is "
        "already known and provided in the 'patch' field.\n"
        "   - Use 'generate_patch_from_instructions' to MODIFY "
        "an existing file when you don't have the exact diff.\n"
        "   - Use 'ast_edit' for STRUCTURAL changes "
        "(rename, delete, extract functions, etc.).\n"
        "3. If the user asks to 'apply the patch to FILE' "
        "WITHOUT providing the diff, you MUST:\n"
        "   a) first read the target file with 'read_file'\n"
        "   b) then use 'generate_patch_from_instructions' "
        "with clear instructions describing the intended change.\n"
        "   NEVER use 'apply_patch' when no diff is available.\n"
        "4. If a file already exists and you want to modify it, "
        "use 'generate_patch_from_instructions' or 'ast_edit', "
        "not 'write_file'.\n"
        "5. For new files, use 'write_file' with 'new_content'.\n"
        "6. ALWAYS start your plan with a 'list' or 'search' step "
        "to discover available files. Never assume a file exists.\n"
        "7. If you need to execute a command (e.g., run tests, "
        "install packages), use the 'execute' type with "
        "'run_command'.\n"
        "8. Use 'analysis' ONLY when the task is genuinely "
        "ambiguous or requires understanding the codebase first. "
        "NEVER use it for simple, well-defined tasks.\n\n"
    )


# ---------------------------------------------------------------------------
# HELPERS - TOOL RULES
# ---------------------------------------------------------------------------

def _build_tool_rules() -> str:
    """Construit les règles de sélection d'outils."""
    return (
        "TOOL SELECTION RULES:\n"
        "1. Use 'write_file' to CREATE new files "
        "(requires 'new_content')\n"
        "2. Use 'apply_patch' ONLY to APPLY an already-known "
        "unified diff (requires 'patch' with the diff body)\n"
        "3. Use 'generate_patch_from_instructions' to MODIFY "
        "existing files (requires 'instructions')\n"
        "4. Use 'edit_file' to MODIFY existing files with full "
        "content (requires 'new_content')\n"
        "5. Use 'ast_edit' for STRUCTURAL changes or EXTRACTION "
        "(rename, delete, insert, extract_functions, find_symbol, "
        "code_mapper, replace_body)\n"
        "6. Use 'list_files' to LIST files in a directory "
        "(type 'list')\n"
        "7. Use 'search_in_files' to SEARCH for text in files "
        "(type 'search')\n"
        "8. Use 'create_directory' to CREATE a directory "
        "(type 'edit')\n"
        "9. Use 'delete_file' to DELETE a file (type 'edit')\n"
        "10. Use 'summarize_project' to SUMMARIZE the project "
        "(type 'edit')\n"
        "11. Use 'analyze_dependencies' to ANALYZE dependencies "
        "(type 'edit')\n"
        "12. Use 'generate_architecture' to GENERATE architecture "
        "diagram (type 'edit')\n"
        "13. Use 'read_file' to READ a file (type 'read')\n"
        "14. Use 'run_command' to EXECUTE a shell command "
        "(type 'execute')\n"
        "15. Use 'analysis' to REQUEST AN ANALYSIS from the "
        "AnalysisAgent when the task is ambiguous or complex. "
        "DO NOT use it for simple tasks. (type 'analysis')\n\n"
        "The path must be from the list above for modifications.\n"
        "Never invent a file path without first listing available "
        "files.\n"
        "For new files, the path can be new (not in the list).\n\n"
        "IMPORTANT: If you need to create a file AND modify it, "
        "do it in ONE step using 'write_file' with the final "
        "content.\n"
        "Do NOT create the file with 'write_file' and then modify "
        "it with 'generate_patch_from_instructions'.\n\n"
    )


# ---------------------------------------------------------------------------
# HELPERS - EXAMPLES
# ---------------------------------------------------------------------------

def _build_examples() -> str:
    """Construit les exemples de steps."""
    return (
        # AST edit examples
        "Example for extracting functions:\n"
        '{"type": "ast_edit", "tool": "ast_edit", "path": "hello.py", '
        '"language": "python", "operation": "extract_functions", '
        '"target": {}}\n\n'

        "Example for finding symbols:\n"
        '{"type": "ast_edit", "tool": "ast_edit", "path": "hello.py", '
        '"language": "python", "operation": "find_symbol", '
        '"target": {"symbol": "greet"}}\n\n'

        "Example for renaming symbol:\n"
        '{"type": "ast_edit", "tool": "ast_edit", "path": "hello.py", '
        '"language": "python", "operation": "rename_symbol", '
        '"target": {"symbol": "greet", "new_name": "say_hello"}}\n\n'

        "Example for editing function:\n"
        '{"type": "ast_edit", "tool": "ast_edit", "path": "hello.py", '
        '"language": "python", "operation": "replace_body", '
        '"target": {"function": "greet", '
        '"new_body": "return f\\"Hello, {name}!\\""}}\n\n'

        "Example for mapping codebase:\n"
        '{"type": "ast_edit", "tool": "ast_edit", "path": ".", '
        '"language": "python", "operation": "code_mapper", '
        '"target": {}}\n\n'

        # Read example
        "Example for reading a file:\n"
        '{"type": "read", "tool": "read_file", "path": "hello.py"}\n\n'

        # Write example (new file)
        "Example for new file (USE THIS for creating new files):\n"
        '{"type": "edit", "tool": "write_file", "path": '
        '"new_file.py", "new_content": "def hello(): pass"}\n\n'

        # Apply patch WITH explicit diff
        "Example for applying an EXPLICIT patch "
        "(USE THIS ONLY when the unified diff is already known):\n"
        '{"type": "edit", "tool": "apply_patch", "path": "hello.py", '
        '"patch": "--- hello.py\\n+++ hello.py\\n@@ -1,3 +1,3 @@\\n'
        ' def greet(name):\\n-    return \\"Hello \\" + name\\n'
        '+    return \\"Hello, \\" + name\\n"}\n\n'

        # Apply patch WITHOUT explicit diff (MOST COMMON CASE)
        "Example for applying a patch to a file when the user says "
        "'apply the patch to X' but does NOT provide the diff "
        "(USE THIS pattern - read first, then generate):\n"
        "  Step 1 (read current content):\n"
        '{"type": "read", "tool": "read_file", "path": "hello.py"}\n'
        "  Step 2 (generate the change from the user request):\n"
        '{"type": "edit", "tool": "generate_patch_from_instructions", '
        '"path": "hello.py", "instructions": '
        '"Apply the patch requested by the user: <describe the change>"}\n\n'

        # Modify existing file (generic)
        "Example for modifying an existing file:\n"
        '{"type": "edit", "tool": "generate_patch_from_instructions", '
        '"path": "hello.py", "instructions": '
        '"Change the function to return f-string"}\n\n'

        # List example
        "Example for listing files:\n"
        '{"type": "list", "tool": "list_files", "path": ".", '
        '"max_depth": 4}\n\n'

        # Search example
        "Example for searching in files:\n"
        '{"type": "search", "tool": "search_in_files", '
        '"query": "greet", "path": "hello.py"}\n\n'

        # Filesystem examples
        "Example for creating a directory:\n"
        '{"type": "edit", "tool": "create_directory", "path": "src"}\n\n'

        "Example for deleting a file:\n"
        '{"type": "edit", "tool": "delete_file", "path": "test.txt"}\n\n'

        # Execute example
        "Example for executing a command "
        "(USE THIS for running tests, checking installations):\n"
        '{"type": "execute", "tool": "run_command", '
        '"command": "pytest", "timeout": 30}\n\n'

        # Analysis example (rare, only for ambiguous tasks)
        "Example for requesting an analysis "
        "(USE THIS ONLY when the task is ambiguous or complex):\n"
        '{"type": "analysis", "content": '
        '"Analyze the codebase structure to determine '
        'where to add the new feature."}\n\n'
    )


# ---------------------------------------------------------------------------
# HELPERS - FOOTER
# ---------------------------------------------------------------------------

def _build_footer() -> str:
    """Construit le pied du prompt."""
    return (
        "Return a valid JSON plan at the end of your response.\n"
        "The JSON must contain 'goal' and 'steps'.\n"
        "Each step must have a 'type' and the required parameters.\n"
        "Do not include any text after the JSON.\n"
    )
