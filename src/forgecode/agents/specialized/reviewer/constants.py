# agents/specialized/reviewer/constants.py

from __future__ import annotations

# Constantes du ReviewerAgent.
# Types de steps auto-approuvés (ne modifient pas le code)
AUTO_APPROVE_STEP_TYPES = frozenset({
    "read", "analysis", "command", "test", "list", "search",
    "edit", "patch", "finish",
})

# Tools auto-approuvés (ne modifient pas le code)
AUTO_APPROVE_TOOLS = frozenset({
    "read_file", "list_files", "search_in_files", "file_exists",
    "git_status", "git_diff", "summarize_project", "analyze_dependencies",
    "generate_architecture", "find_symbol", "code_mapper",
    "create_directory", "delete_file",
    "generate_patch_from_instructions", "apply_patch", "ast_edit",
    "search_web", "scrape_url",
})
# NOTE (dette #21) : "write_file" a été retiré de cette liste.
# La décision d'auto-approve est désormais prise par signal
# (_signal_file_creation) qui distingue création (auto-approve)
# et écrasement (review LLM).

# Types de steps qui éditent réellement du contenu
EDIT_STEP_TYPES = frozenset({
    "ast_edit", "file_edit", "edit", "patch", "write_file",
})

# Types de steps sans impact code (auto-approve si pas de contenu)
NON_EDIT_STEP_TYPES = frozenset({
    "analysis", "read", "list", "search",
})

# Types de steps de contrôle (auto-approve sans patch)
CONTROL_STEP_TYPES = frozenset({
    "review", "finish", "analysis", "list", "search", "read",
})

# Taille maximale du contenu à reviewer
MAX_CONTENT_LENGTH = 4000
