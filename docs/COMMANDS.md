# Commandes ForgeCode

## CLI (one-shot)

| Commande | Transport | Description |
|---|---|---|
| `forge` | CLI | Lance la TUI (sans argument) |
| `forge chat` | CLI | Lance la TUI (alias) |
| `forge version` | CLI | Version ForgeCode + Python |
| `forge config` | CLI | Configuration active (`--json`) |
| `forge doctor` | CLI | Diagnostic (`--json`) |
| `forge sandbox` | CLI | Permissions sandbox |
| `forge summary` | CLI | Résumé du projet (`--format`, `--output`) |
| `forge help` | CLI | Liste des commandes |
| `forge memory long-term stats` | CLI | Compteurs mémoire vectorielle |
| `forge memory long-term search <q>` | CLI | Recherche sémantique |
| `forge memory long-term prune` | CLI | Suppression ciblée |
| `forge memory long-term clear --yes` | CLI | Vidage complet |
| `forge memory long-term download-model` | CLI | Pré-télécharge SBERT |
| `forge init` | CLI legacy | Wizard d'init (interactif) |
| `forge benchmark` | CLI legacy | Benchmark agentique |
| `forge rank` | CLI legacy | Ranking pondéré |
| `forge context-rank` | CLI legacy | Ranking contexte |
| `forge memory` | CLI legacy | Sous-Typer mémoire (rétro-compat) |

## TUI (interactive)

| Commande | Transport | Description |
|---|---|---|
| `/help` | TUI | Liste des commandes |
| `/version` | TUI | Version ForgeCode + Python |
| `/config` | TUI | Configuration active |
| `/sandbox` | TUI | Permissions sandbox |
| `/status` | TUI | État de la session |
| `/mode <react\|auto\|autonomous>` | TUI | Change le mode |
| `/budget <n>` | TUI | Change le budget |
| `/files` | TUI | Liste les fichiers du workspace |
| `/model list\|current\|use <name>` | TUI | Gestion des modèles LLM |
| `/run <objective>` | TUI | Lance un run autonome |
| `/memory` | TUI | Aide mémoire |
| `/memory procedural stats` | TUI | Stats mémoire procédurale |
| `/memory procedural forget <id>` | TUI | Oublier un record |
| `/memory procedural show <id>` | TUI | Détail d'un record |
| `/quit` / `/exit` | TUI | Quitte la TUI |

## Rétro-compatibilité

| Ancien | Nouveau | Statut |
|---|---|---|
| `/memory stats` | `/memory procedural stats` | ⚠️ Déprécié (warning affiché) |
| `forge memory stats` | `forge memory long-term stats` | ⚠️ Déprécié (mais fonctionne) |

Les commandes dépréciées seront **supprimées en v1.0**.

## Commandes CLI-only (pas en TUI)

- `memory.long-term` (vector store, maintenance scriptable)
- `summary` (génération de résumé)
- `benchmark`, `rank`, `context-rank` (wrappers argparse)
- `init` (wizard interactif)

## Commandes TUI-only (pas en CLI)

- `status`, `mode`, `budget`, `files`, `model`, `run` (état de session)
- `memory.procedural` (records de session)
- `quit`, `exit` (actions de session)
