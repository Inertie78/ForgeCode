# Bench agentique — Guide et résultats

**Dernière mise à jour** : 2026-10-10
**Version** : v0.8.4

---

## 📋 Vue d'ensemble

Le bench agentique ForgeCode mesure la performance des workflows
multi-agents (planner → coder → tester → debugger → reviewer) sur
des tâches de refactoring, d'extraction et de génération de code.

**Composants** :

- `src/forgecode/benchmarks/agentic/` — harness, scorer, sandbox, tasks
- `src/forgecode/benchmarks/agentic/tasks/*.json` — tâches (16)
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

## 📚 Liste des 16 tâches

| Tâche | Catégorie | Description | Difficile ? |
|---|---|---|---|
| `algo` | Basic | Quicksort | Non |
| `api` | Basic | Parse JSON safe | Non |
| `bug_fix` | Basic | Corriger `add` (a-b au lieu de a+b) | Non |
| `feature` | Basic | Ajouter méthode à une classe | Non |
| `fibonacci` | Basic | Fibonacci | Non |
| `refactor` | Basic | Fonction → classe | Non |
| `analysis_explore` | Advanced | Analyse de code | Moyen |
| `architect_complex` | Advanced | Refactoring multi-fichiers complexe | Moyen |
| `architect_refactor` | Advanced | Refactoring multi-fichiers | Moyen |
| `debug_complex` | Advanced | Débugger fonction complexe | Moyen |
| `refactor_split` | Refactor | Split monolithe en 3 fichiers | Moyen |
| **`refactor_complex_class`** | Refactor | 3 classes ABC + héritage + factory | **Difficile** |
| **`refactor_algorithmic`** | Refactor | O(n²) → O(n) | **Difficile** |
| `extract_class_with_decorators` | Refactor | @property / @setter / @staticmethod | Moyen |
| **`fix_subtle_bug`** | Quality | Piège subtil (off-by-one) | **Difficile** |
| **`async_conversion`** | Quality | Sync → async (asyncio.gather) | **Difficile** |

**Catégories** (Makefile) :

- `BENCH_TASKS_REFACTOR` : refactor + refactor_split + refactor_complex_class + refactor_algorithmic + extract_class_with_decorators (5)
- `BENCH_TASKS_QUALITY` : fix_subtle_bug + async_conversion (2)
- `BENCH_TASKS_QUICK` : refactor_split + extract_class_with_decorators + refactor_complex_class (3)
- `BENCH_TASKS_ALL` : 7 tâches clés

---

## 🚀 Usage

### Via Makefile (recommandé)

```bash
# Diagnostic
make bench-list           # Lister les tâches
make bench-verify         # Vérifier les tests externes
make bench-summary        # Résumé court (7 derniers runs)

# Bench mono-modèle
make bench-7b             # 7b sur 7 tâches (~15 min)
make bench-14b            # 14b sur 7 tâches (~30 min)
make bench-32b            # 32b sur 7 tâches (~1h, préchargement auto)

# Bench mono-tâche
make bench-task TASK=refactor_split MODEL=7b
make bench-task TASK=fix_subtle_bug MODEL=14b

# Bench par catégorie
make bench-refactor       # Refactor (7b)
make bench-quality        # Quality (7b)

# Bench multi-modèles
make bench-multi          # 7b + 14b + 32b sur 7 tâches (~2h)
make bench-multi-14b      # 7b + 14b
make bench-multi-32b      # 7b + 32b

# Rapports
make bench-report         # Tableau comparatif complet
make bench-summary        # Résumé court

# Nettoyage
make bench-clean          # Supprime TOUS les runs
make bench-clean-reports  # Rapports markdown uniquement
```

### Directement avec `forge`

```bash
forge benchmark --mode orch --task refactor_split --runs 3
forge benchmark --mode orch --task refactor_split --runs 3 \
    --models-config config/models_7b.json
forge benchmark --list-tasks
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

## 📊 Résultats — Bench multi-modèles (2026-10-10)

### Protocole

- **Tâches** : 7 tâches clés (refactor_split, extract_class_with_decorators,
  refactor_complex_class, refactor, refactor_algorithmic, fix_subtle_bug,
  async_conversion)
- **Modèles** : Qwen 2.5 Coder 7b / 14b / 32b (Q4_K_M)
- **Configs invariantes** : planner, reasoning, architect, reviewer identiques
- **Runs** : 1 par (tâche × modèle)
- **Machine** : Debian 12, Ryzen 7600X, RTX 3060 12 GB

### Résultats préliminaires

| Tâche | 7b | 14b | 32b |
|---|---|---|---|
| `refactor_split` | ✅ 0.913 | ✅ 0.913 | ✅ 0.913 |
| `extract_class_with_decorators` | ✅ 0.913 | ✅ 0.913 | ✅ 0.913 |
| `refactor_complex_class` | ✅ 0.910 | ✅ 0.910 | ✅ 0.910 |
| `fix_subtle_bug` | ? | ? | ? |
| `refactor_algorithmic` | ? | ? | ? |
| `async_conversion` | ? | ? | ? |
| `refactor` | ? | ? | ? |

*Résultats à compléter après `make bench-multi`.*

### Conclusion provisoire

**Sur les 3 tâches déjà mesurées, les 3 modèles se valent** (0.910-0.913).

**Analyse** :
- Les tâches **structurées** (multi-fichiers, décorateurs) ne discriminent pas
- ForgeCode **compense** les faiblesses des petits modèles via :
  - Plans explicites (`StepsCleanup`)
  - Outils déterministes (`auto_refactor`, `extract_to_file`)
  - Quality gate

---

## 🖥️ Recommandation matérielle

| Modèle | Taille | CPU/GPU | Temps/run | Verdict |
|---|---|---|---|---|
| **qwen2.5-coder:7b-instruct** | 4.7 GB | **100% GPU** | ~1 min | 🥇 **Recommandé** |
| qwen2.5-coder:14b-instruct-q4_K_M | 9.0 GB | 100% GPU | ~2 min | 🥈 Alternative |
| qwen2.5-coder:32b-instruct-q4_K_M | 21 GB | **50/50 CPU/GPU** | ~5 min | 🚫 Non viable |

**Le 32b n'est pas viable** sur RTX 3060 12 GB :
- Modèle à 21 GB → Ollama splitte 50/50 CPU/GPU
- **5× plus lent** que le 7b
- **503 server busy** sans préchargement manuel
- `ollama ps` : `PROCESSOR: 50%/50% CPU/GPU` sur 21 GB

**Config recommandée** : `qwen2.5-coder:7b-instruct` pour le rôle `coding`.

---

## 🐛 Bugs résolus

### #31 — Imports croisés manquants (2026-10-10)

**Symptôme** : tous les modèles scoraient 0.513 (plafond) car le
test externe échouait sur `TestUtils`.

**Cause** : le prompt `refactor_split.json` demandait uniquement
`from re import sub` pour `utils.py`, mais `validate_user` utilise
le type `User` → `NameError`.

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

### #32 — `StepsCleanup` inverse source/target (2026-10-10)

**Symptôme** : sur `refactor_complex_class`, les 3 `extract_to_file`
échouaient avec `"Source file does not exist: base.py"`.

**Cause** : `StepsCleanup` propage le `target` de la 1ère étape comme
`source` des étapes suivantes (confond cascade et extraction multiple).

**Fix temporaire** : ajouter `SOURCE FILE: shapes.py` et
`From shapes.py,` dans les instructions pour que `_extract_source`
trouve le bon fichier **avant** le fallback `user_input`.

**Résultat** : score passe de 0.510 → **0.785** → **0.910** (avec
fix `from base import Shape` pour les type hints).

**Dette résiduelle** : corriger `StepsCleanup` pour distinguer
proprement extraction multiple vs cascade (voir #32-bis).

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
| `tasks/*.json` | Définition des tâches (16) |
| `tasks/external_tests/*.py` | Vérité terrain |
| `scripts/bench_compare.py` | Script de comparaison |

---

## 🔗 Voir aussi

- `docs/BUGS.md` — bugs connus (#31, #31-bis, #32)
- `docs/QUALITY.md` — quality gate (pylint + xenon)
- `docs/CHANGELOG.md` — historique des versions
- `README.md` — vue d'ensemble du projet
