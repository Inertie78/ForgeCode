# benchmarks/agentic/run/main.py

"""Point d'entrée du CLI."""

from __future__ import annotations

import sys
from typing import Optional, Sequence

from forgecode.benchmarks.agentic.prompt_sources import (
    BenchPromptSource,
    ProdPromptSource,
)

from .errors import CLIError
from .llm_mode import _execute
from .loader import _run_list_specs, _run_list_tasks
from .orch_mode import _execute_orch
from .parser import _validate_args, build_parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """
    Point d'entrée du CLI. Retourne TOUJOURS un code de sortie (int).

    Returns:
        0 = succès, 1 = erreur utilisateur ou erreur d'exécution.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # --- Modes spéciaux (pas de validation d'args) ---
    if args.list_specs:
        return _run_list_specs(args)
    if args.list_tasks:
        return _run_list_tasks(args)

    # --- Exécution standard ---
    try:
        _validate_args(args)
        if args.mode == "orch":
            return _execute_orch(args)
        if args.mode == "llm-prod":
            return _execute(args, prompt_source=ProdPromptSource())
        return _execute(args, prompt_source=BenchPromptSource())
    except CLIError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n⏸️  Interrompu par l'utilisateur", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
