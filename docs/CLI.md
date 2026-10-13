# CLI `forge` — Référence

Le CLI unifié `forge` regroupe toutes les commandes de ForgeCode.

## Vue d'ensemble

```bash
forge --help
```

```
Commands:
  chat       Lance le chat interactif ForgeCode.
  benchmark  Lance le benchmark agentique (orch, llm, llm-prod, simple).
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
forge benchmark --mode llm-prod --runs 3
forge benchmark --spec llama3.1-8b-q4km-ollama --task fibonacci
forge benchmark --task algo --runs 1        # debugging rapide

# Avec une config multi-modèles
forge benchmark --mode orch --models-config config/models_7b.json
```

### Options principales

| Option | Description |
|---|---|
| `--mode {llm,llm-prod,orch}` | Mode de benchmark (défaut : llm) |
| `--runs N` | Nombre de runs par tâche |
| `--spec SPEC_ID` | Limiter à une spec (mode llm) |
| `--spec-orch SPEC_ID` | Limiter à une orch spec (mode orch) |
| `--task TASK_ID` | Limiter à une tâche |
| `--specs-file PATH` | Fichier de specs personnalisé |
| `--models-config PATH` | Fichier models.json |
| `--warmup N` | Runs de warmup (non scorés) |
| `--max-debug N` | Nombre max d'itérations de debug |
| `--timeout S` | Timeout par run (secondes) |
| `--no-save` | Ne pas sauvegarder le rapport |
| `-q`, `--quiet` | Sortie silencieuse |

### Via Makefile

Le Makefile fournit des raccourcis pour les cas fréquents :

```bash
make bench-list           # Lister les tâches
make bench-7b             # 7b sur 13 tâches
make bench-14b            # 14b sur 13 tâches
make bench-32b            # 32b sur 13 tâches
make bench-multi          # 3 modèles × 7 tâches clés
make bench-quick-tasks    # 3 tâches rapides
make bench-refactor       # 4 tâches de refactoring
make bench-quality        # 2 tâches de qualité
make bench-task TASK=refactor_split MODEL=7b
make bench-report         # Tableau comparatif
make bench-clean          # Nettoyer les runs
```

Voir `docs/BENCH.md` pour le guide complet.

---

## `forge rank`

Génère le classement pondéré des modèles.

### Lister les profils

```bash
forge rank --list-profiles
```

### Classer

```bash
forge rank                       # profil par défaut (quality)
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
ForgeCode 0.8.5
Python 3.11.x
```

---

## Qualité (Makefile)

En plus des commandes `forge`, le Makefile fournit les cibles de qualité :

```bash
make quality           # suite complète : lint + complexity + maintainability + size + test
make lint              # pylint 10.00/10
make test              # 2611 tests
make complexity        # radon + xenon (0 bloc C — dette #35 résolue)
make maintainability   # radon mi
make size              # radon raw
```

Voir `docs/QUALITY.md` pour le guide complet.

---

## Compatibilité

L'ancien point d'entrée `python main.py <commande>` reste fonctionnel :

```bash
python main.py chat        # équivalent à `forge chat`
python main.py version     # équivalent à `forge version`
```

Les commandes historiques `python -m forgecode.benchmarks.agentic.run`
restent également disponibles (compat).

## Aide contextuelle

Chaque commande supporte `--help` (délégué au CLI argparse sous-jacent) :

```bash
forge benchmark --help
forge rank --help
forge chat --help
forge config --help
```
