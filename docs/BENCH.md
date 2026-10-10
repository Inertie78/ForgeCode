# Bench agentique — Guide et résultats

**Dernière mise à jour** : 2026-10-10
**Version** : v0.8.2

---

## 📋 Vue d'ensemble

Le bench agentique ForgeCode mesure la performance des workflows
multi-agents (planner → coder → tester → debugger → reviewer) sur
des tâches de refactoring, d'extraction et de génération de code.

**Composants** :

- `src/forgecode/benchmarks/agentic/` — harness, scorer, sandbox, tasks
- `src/forgecode/benchmarks/agentic/tasks/*.json` — tâches
- `src/forgecode/benchmarks/agentic/tasks/external_tests/*.py` — vérité terrain
- `config/models*.json` — configs multi-modèles

**Score** : pondéré sur 6 dimensions (voir `scorer.py`) :

| Critère | Poids | Description |
|---|---|---|
| `SANDBOX` | 0.40 | Les tests LLM passent |
| `EXTERNAL_TESTS` | 0.40 | Les tests externes passent (granulaire depuis v0.8.2) |
| `TESTS_COUNT` | 0.10 | Respect de la spec (`min_tests`) |
| `NAMING` | 0.05 | Noms de fonctions/classes attendus |
| `TYPES` | 0.05 | Type hints / docstrings |
| `QUALITY` | 0.25 | pylint + xenon (opt-in via `expected.quality`) |

---

## 🚀 Usage

### Lancer un bench

```bash
cd ~/Documents/programation/ForgeCode
source .venv/bin/activate

# Bench par défaut (config/models.json)
forge benchmark --mode orch --task refactor_split --runs 3

# Bench avec config alternative
forge benchmark --mode orch --task refactor_split --runs 3 \
    --models-config config/models_7b.json

# Lister les tâches disponibles
forge benchmark --list-tasks

# Lister les specs disponibles
forge benchmark --list-specs
```

### Options utiles

| Option | Description |
|---|---|
| `--mode orch` | Mode orchestrateur (planner → coder → tester) |
| `--task TASK_ID` | Cibler une seule tâche |
| `--runs N` | N runs par cellule (défaut 1) |
| `--warmup N` | Warmups jetés (défaut 0) |
| `--models-config PATH` | Fichier de config modèles alternatif |
| `--no-save` | Ne pas écrire les rapports |
| `-q` | Mode silencieux (utile en arrière-plan) |

### Sortie

- `src/forgecode/benchmarks/agentic/report.md` — rapport lisible
- `src/forgecode/benchmarks/agentic/runs/*.json` — archivage JSON complet
- `src/forgecode/benchmarks/agentic/runs/current.json` — symlink vers le dernier

---

## 📊 Résultats — Bench multi-modèles `refactor_split` (2026-10-10)

### Protocole

- **Tâche** : `refactor_split` (split d'un monolithe en 3 fichiers)
- **Modèles comparés** : Qwen 2.5 Coder 7b / 14b / 32b (Q4_K_M)
- **Configs invariantes** : planner, reasoning, architect, reviewer identiques
- **Runs** : 3 par modèle
- **Machine** : Debian 12, Ryzen 7600X, RTX 3060 12 GB

### Résultats

| Modèle | Score | `external_passed` | Temps/run | CPU/GPU | Verdict |
|---|---|---|---|---|---|
| **qwen2.5-coder:7b-instruct** | **0.913** | ✅ True | ~1 min | 100% GPU | 🥇 **Recommandé** |
| qwen2.5-coder:14b-instruct-q4_K_M | **0.913** | ✅ True | ~2 min | 100% GPU | 🥈 Alternative |
| qwen2.5-coder:32b-instruct-q4_K_M | **0.913** | ✅ True | ~5 min | **50/50 CPU/GPU** | 🚫 À éviter |

### Analyse

**Les 3 modèles se valent sur cette tâche.** Le score de 0.913 est
plafonné par les critères `tests_count`, `naming`, `types` qui ne
discriminent pas.

**Le 32b n'est PAS viable** sur RTX 3060 12 GB :

- Modèle à 21 GB → Ollama doit spliter 50/50 CPU/GPU
- **5× plus lent** que le 7b
- **503 server busy** sans préchargement manuel
- `ollama ps` : `PROCESSOR: 50%/50% CPU/GPU` sur 21 GB

**Recommandation de config** : `qwen2.5-coder:7b-instruct`

- Score max
- 2× plus rapide que le 14b
- Libère de la VRAM pour les autres rôles

---

## 🐛 Bugs résolus

### #31 — Imports croisés manquants (2026-10-10)

**Symptôme** : tous les modèles scoraient 0.513 (plafond) car le
test externe échouait sur `TestUtils`.

**Cause** : le prompt `refactor_split.json` demandait uniquement
`from re import sub` pour `utils.py`, mais `validate_user` utilise
le type `User` → `NameError: name 'User' is not defined`.

**Fix** : ajouter `from models import User` dans les instructions
de l'étape 4.

**Résultat** : score passe de 0.513 → **0.913** (+0.40).

### #31-bis — Scorer binaire trop grossier (2026-10-10)

**Symptôme** : `external_passed: bool` binaire → un seul test raté
sur 24 = 0 sur 40% du score.

**Fix** :

- `SandboxResult.external_score: Optional[float]` (ratio [0, 1])
- `_parse_external_score()` : parse la sortie pytest
- `_score_external_tests()` granulaire avec fallback binaire

**Résultat** : discrimination granulaire entre modèles.

---

## 🎯 Configurations multi-modèles

**Fichiers** :

- `config/models.json` — config par défaut (14b)
- `config/models_7b.json` — Qwen 2.5 Coder 7b
- `config/models_14b.json` — Qwen 2.5 Coder 14b
- `config/models_32b.json` — Qwen 2.5 Coder 32b

**Créer une config alternative** :

```bash
cp config/models.json config/models_custom.json
# Éditer le bloc "coding_*" pour changer le modèle
```

**Important** : garder `"role": "coding"` pour le routage.

---

## 📚 Fichiers liés

| Fichier | Rôle |
|---|---|
| `harness.py` | Orchestration du bench |
| `scorer.py` | Calcul du score |
| `sandbox.py` | Exécution isolée (pytest) |
| `workflow_orch.py` | Pipeline AgentOrchestrator |
| `tasks/*.json` | Définition des tâches |
| `tasks/external_tests/*.py` | Vérité terrain |

---

## 🔗 Voir aussi

- `docs/BUGS.md` — bugs connus (dont #31)
- `docs/QUALITY.md` — quality gate (pylint + xenon)
- `docs/CHANGELOG.md` — historique des versions
