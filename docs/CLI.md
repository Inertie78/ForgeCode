# CLI `forge` — Référence

Le CLI unifié `forge` regroupe toutes les commandes de ForgeCode.

## Vue d'ensemble

```bash
forge --help
```

```
Commands:
  chat       Lance le chat interactif ForgeCode.
  benchmark  Lance le benchmark agentique (orch, llm, simple).
  rank       Génère le classement pondéré des modèles.
  config     Affiche la configuration active.
  version    Affiche la version de ForgeCode.
```

---

## `forge chat`

Lance le chat interactif ForgeCode.

```bash
forge chat           # chat normal
forge chat --auto    # mode autonome (itération automatique)
```

---

## `forge benchmark`

Lance le benchmark agentique.

### Lister les tâches et specs

```bash
forge benchmark --list-tasks
forge benchmark --list-specs
```

### Lancer un benchmark

```bash
forge benchmark --mode orch --runs 3
forge benchmark --mode llm --runs 3
forge benchmark --spec llama3.1-8b-q4km-ollama --task fibonacci
forge benchmark --task algo --runs 1        # debugging rapide
```

### Options principales

| Option | Description |
|---|---|
| `--mode {llm,orch}` | Mode de benchmark (défaut : llm) |
| `--runs N` | Nombre de runs par tâche |
| `--spec SPEC_ID` | Limiter à une spec |
| `--task TASK_ID` | Limiter à une tâche |
| `--specs-file PATH` | Fichier de specs personnalisé |
| `--models-config PATH` | Fichier models.json |
| `--warmup N` | Runs de warmup (non scorés) |
| `--max-debug N` | Nombre max d'itérations de debug |
| `--timeout S` | Timeout par run (secondes) |
| `--no-save` | Ne pas sauvegarder le rapport |
| `-q`, `--quiet` | Sortie silencieuse |

---

## `forge rank`

Génère le classement pondéré des modèles.

### Lister les profils

```bash
forge rank --list-profiles
```

### Classer

```bash
forge rank                       # tous les profils
forge rank --profile speed       # profil "speed"
forge rank -q --no-save          # silencieux, sans sauvegarde
```

### Options principales

| Option | Description |
|---|---|
| `--profile NAME` | Profil de classement |
| `--agentic-runs DIR` | Dossier des runs agentiques |
| `--simple-runs DIR` | Dossier des runs simples |
| `--report-path PATH` | Chemin du rapport markdown |
| `--runs-dir DIR` | Dossier des runs |
| `--no-save` | Ne pas sauvegarder |
| `-q`, `--quiet` | Sortie silencieuse |

---

## `forge config`

Affiche la configuration active.

```bash
forge config          # affichage lisible
forge config --json   # JSON brut
```

---

## `forge version`

Affiche la version de ForgeCode et de Python.

```bash
forge version
```

```
ForgeCode 0.7.0
Python 3.11.2
```

---

## Compatibilité

L'ancien point d'entrée `python main.py <commande>` reste fonctionnel :

```bash
python main.py chat        # équivalent à `forge chat`
python main.py version     # équivalent à `forge version`
```

## Aide contextuelle

Chaque commande supporte `--help` (délégué au CLI argparse sous-jacent) :

```bash
forge benchmark --help
forge rank --help
```
