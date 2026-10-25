# tools/patch/generate_patch_from_instructions/tool_pkg/__init__.py

"""Package tool_pkg — implémentation de ``generate_patch_from_instructions``.

Le tool est découpé en modules spécialisés :

    - ``_validators``        : input validation, path resolution, file reading
    - ``_llm_calls``         : standard LLM call, full-file fallback
    - ``_normalization``     : normalization wrapper (format-agnostic)
    - ``_final_validation``  : reject tokens, syntax, empty
    - ``_generation``        : main generation flow (3 attempts)
    - ``_result``            : ``already_correct_result`` helper

L'API publique (``GeneratePatchFromInstructionsTool``) est ré-exportée
ici pour que les imports existants continuent de fonctionner ::

    from forgecode.tools.patch.generate_patch_from_instructions.tool_pkg import (
        GeneratePatchFromInstructionsTool,
    )
"""

from ._generation import generate_code
from ._llm_calls import call_llm_full_file, call_llm_standard
from ._normalization import normalize_or_fail
from ._result import already_correct_result
from ._validators import read_file, resolve_path, validate_input

__all__ = [
    "already_correct_result",
    "call_llm_full_file",
    "call_llm_standard",
    "generate_code",
    "normalize_or_fail",
    "read_file",
    "resolve_path",
    "validate_input",
]
