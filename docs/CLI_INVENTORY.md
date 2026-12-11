# Inventaire CLI ForgeCode — avant refonte TUI

Document de référence pour la Phase 0 de la refonte.
Chaque entrée indique où la fonctionnalité est reprise dans la nouvelle architecture.

## 1. Commandes CLI actuelles

| Commande | Fonction | Reprise TUI | Reprise headless | Destination code |
|---|---|---|---|---|
| `forge chat` | Chat ReAct interactif | Oui | — | `chat/tui/app.py` (remplace) |
| `forge chat --auto` | Chat ReAct autonome | Slash `/mode auto` | — | `chat/tui/` |
| `forge chat --autonomous` | Boucle autonome | Slash `/mode autonomous` | — | `chat/tui/` |
| `forge chat --autonomous --recall` | + mémoire procédurale | Slash `/recall on` | `--recall` | `chat/tui/` + `cli/commands/chat.py` (headless) |
| `forge chat --autonomous --allow-unknown-files` | Fichiers hors workspace | Slash `/sandbox allow` | `--allow-unknown-files` | `chat/commands/system_commands.py` |
| `forge chat -p "..."` | One-shot | — | Oui (`forge -p`) | `cli/commands/chat.py` |
| `forge benchmark` | Bench agentique | Slash `/benchmark` | Oui | `cli/commands/benchmark.py` (conservé) |
| `forge rank` | Classement modèles | Slash `/rank` | Oui | `cli/commands/rank.py` (conservé) |
| `forge context-rank` | Bench ranking | — | Oui | `cli/commands/context_rank.py` (conservé) |
| `forge config` | Config | Slash `/config` | Oui | `cli/commands/config.py` (conservé) |
| `forge init` | Init workspace | Slash `/init` | Oui | `cli/commands/init.py` (conservé) |
| `forge doctor` | Diagnostic | Slash `/doctor` | Oui | `cli/commands/doctor.py` (conservé) |
| `forge version` | Version | — | Oui | `cli/commands/version.py` (conservé) |
| `forge summary` | Résumé projet | Slash `/summary` | Oui | `cli/commands/summary.py` (conservé) |
| `forge memory stats` | Stats mémoire long-terme | Slash `/memory long stats` | Oui | `cli/commands/memory.py` (conservé) |
| `forge memory search <q>` | Recherche long-terme | Slash `/memory long search` | Oui | `cli/commands/memory.py` (conservé) |
| `forge memory prune` | Purge long-terme | Slash `/memory long prune` | Oui | `cli/commands/memory.py` (conservé) |
| `forge memory clear` | Vidage long-terme | Slash `/memory long clear` | Oui | `cli/commands/memory.py` (conservé) |
| `forge memory download-model` | Téléchargement SBERT | Slash `/memory long download-model` | Oui | `cli/commands/memory.py` (conservé) |

## 2. Slash-commands existantes (chat/commands/)

Conservées telles quelles, exposées via la TUI.

| Module | Slash-commands | Rôle |
|---|---|---|
| `chat_commands.py` | `up`, `down`, `pageup`, `pagedown`, `bottom` | Navigation scroll |
| `file_commands.py` | `loadfile <path>`, `files` | Chargement fichiers |
| `logs_commands.py` | `up`, `down`, `pageup`, `pagedown` | Navigation logs |
| `model_commands.py` | `list`, `current`, `use <n>`, `auto`, `info`, `unload`, `reload`, `load`, `search`, `stats`, `profile` | Gestion modèles |
| `system_commands.py` | `help`, `help_model`, `auto <p>`, `reset`, `clear`, `exit`, `savechat`, `savelog`, `debug` | Système |

## 3. Ce qui est supprimé

| Fichier / dossier | Raison |
|---|---|
| `cli/wrappers.py` | Absorbé dans `chat/tui/commands/dispatch.py` |
| `cli/commands/chat.py` | Remplacé par `chat/tui/app.py` + `cli/commands/chat.py` (headless) |
| `chat/ui/renderer.py` | Remplacé par `chat/tui/layout/transcript.py` |
| `chat/ui/panels.py` | Partiellement remplacé par `chat/tui/layout/panels.py` (Rich mixte) |
| `chat/ui/state.py` | Remplacé par `chat/tui/state.py` |
| `chat/core/console.py` | Remplacé par `chat/tui/layout/` |
| `chat/core/input_utils.py` | Remplacé par `chat/tui/layout/composer.py` |
| `chat/runtime/streaming.py` | Remplacé par le bus (Phase A) + `chat/tui/events/consumer.py` |

## 4. Ce qui est conservé

| Fichier / dossier | Raison |
|---|---|
| `chat/commands/*` | Logique métier des slash-commands, indépendante du rendu |
| `chat/core/chat_modes_pkg/*` | Modes normal/auto, résumé, extraction |
| `chat/runtime/router.py` | Dispatch des commandes |
| `chat/runtime/chat_loop.py` | Boucle interactive (adaptée pour émettre sur le bus) |
| `chat/ui/state_factory/*` | Logique de refresh, indépendante du rendu |
| `cli/commands/benchmark.py` | Headless |
| `cli/commands/rank.py` | Headless |
| `cli/commands/context_rank.py` | Headless |
| `cli/commands/config.py` | Headless |
| `cli/commands/init.py` | Headless |
| `cli/commands/doctor.py` | Headless |
| `cli/commands/version.py` | Headless |
| `cli/commands/summary.py` | Headless |
| `cli/commands/memory.py` | Headless (mémoire long-terme) |

## 5. Ajouts à prévoir

| Module | Slash-command / commande | Rôle |
|---|---|---|
| `chat/commands/memory_commands.py` (nouveau) | `/memory stats` | Stats mémoire procédurale |
| `chat/commands/memory_commands.py` (nouveau) | `/memory show <id>` | Récupère un record |
| `chat/commands/memory_commands.py` (nouveau) | `/memory forget <id>` | Supprime un record |
| `chat/commands/memory_commands.py` (nouveau) | `/memory recall <obj>` | Test recall |
| `chat/commands/system_commands.py` (étendu) | `/budget <it> <s> <tok>` | Budget custom |
| `chat/commands/system_commands.py` (étendu) | `/status` | Dernier `LoopResult` |
| `chat/commands/system_commands.py` (étendu) | `/sandbox allow\|deny` | Permissions |
| `chat/commands/system_commands.py` (étendu) | `/mode react\|auto\|autonomous` | Bascule mode |
| `chat/commands/system_commands.py` (étendu) | `/follow on\|off` | Auto-follow |
| `cli/commands/memory.py` (étendu) | `forge memory procedural stats\|show\|forget` | Mémoire procédurale headless |
