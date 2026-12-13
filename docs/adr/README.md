# Architecture Decision Records (ADR)

Registre des décisions structurantes de ForgeCode.

## Format

Chaque ADR suit le template :
- **Contexte** : pourquoi on s'est posé la question
- **Décision** : ce qu'on a choisi
- **Justification** : pourquoi
- **Conséquences** : ce que ça implique

## Index

| ADR | Titre | Statut |
|---|---|---|
| [ADR-001](001-registre-unifie.md) | Registre unifié + 2 transports | ✅ Accepté |
| [ADR-002](002-command-context-protocol.md) | `CommandContext` Protocol (rendu transport-agnostique) | ✅ Accepté |
| [ADR-006](006-injection-registre.md) | Injection du registre (pas de singleton) | ✅ Accepté |
| [ADR-013](013-state-dans-context.md) | `state` dans `CommandContext` | ✅ Accepté |
| [ADR-016](016-run-objective.md) | `run_objective` dans `CommandContext` | ✅ Accepté |
| [ADR-027](027-chat-launch-tui-injecte.md) | `chat` avec `launch_tui` injecté | ✅ Accepté |
| [ADR-028](028-doctor-delegation-legacy.md) | `doctor` délègue à `cli/commands/doctor.py` | ⚠️ Dette v2.0 |
| [ADR-029](029-points-entree.md) | Points d'entrée physiques vs utilisateur | ✅ Accepté |

## ADR non documentées (détails d'implémentation)

Les ADR 003-005, 007-012, 014-015, 017-026 sont des détails
d'implémentation (nommage, ordre des commits, parsing d'args, etc.)
documentés dans le code (docstrings + commentaires).
