# Bench agentique — Guide et résultats

**Dernière mise à jour** : 2026-10-13
**Version** : v0.8.6 (post-#35, packages refactorés)

> **Note** : depuis le chantier #35 (2026-10-13), `harness.py`,
> `scorer.py`, `sandbox.py`, `workflow_orch.py`, `report.py` et
> `run.py` sont des **packages** (dossier + sous-modules) au lieu de
> fichiers uniques. Les imports externes sont inchangés grâce aux
> `__init__.py` de réexport.

---

## 📋 Vue d'ensemble

Le bench agentique ForgeCode mesure la performance des workflows
multi-agents sur des tâches de refactoring, d'extraction et de
génération de code.

**Composants** :

- `src/forgecode/benchmarks/agentic/` — harness, scorer, sandbox, tasks
- `src/forgecode/benchmarks/agentic/tasks/*.json` — tâches (13)
- `src/forgecode/benchmarks/agentic/tasks/external_tests/*.py` — vérité terrain
- `config/models*.json` — configs multi-modèles

**Score** : pondéré sur 6 dimensions (voir `scorer/`) :

| Critère | Poids | Description |
|---|---|---|
| `SANDBOX` | 0.40 | Les tests LLM passent |
| `EXTERNAL_TESTS` | 0.40 | Les tests externes passent (granulaire) |
| `TESTS_COUNT` | 0.10 | Respect de la spec (`min_tests`) |
| `NAMING` | 0.05 | Noms de fonctions/classes attendus |
| `TYPES` | 0.05 | Type hints / docstrings |
| `QUALITY` | 0.25 | pylint + xenon (opt-in via `expected.quality`) |

**Énergie** : mesurée via NVML (GPU) + estimation TDP (CPU).

---

## 📚 Liste des 13 tâches valides

| Tâche | Catégorie | Description |
|---|---|---|
| `fibonacci` | Quick | Fibonacci |
| `algo` | Quick | Quicksort |
| `bug_fix` | Quick | Corriger `add` (a-b au lieu de a+b) |
| `api` | Base | Parse JSON safe |
| `feature` | Base | Ajouter méthode à une classe |
| `debug_complex` | Base | Débugger fonction complexe |
| `analysis_explore` | Base | Analyse de code |
| `refactor_split` | Refactor | Split monolithe en 3 fichiers |
| `refactor_complex_class` | Refactor | 3 classes ABC + héritage + factory |
| `refactor_algorithmic` | Refactor | O(n²) → O(n) |
| `extract_class_with_decorators` | Refactor | @property/@setter/@staticmethod |
| `fix_subtle_bug` | Quality | Piège subtil (off-by-one) |
| `async_conversion` | Quality | Sync → async (asyncio.gather) |

**Catégories** (Makefile) :

- `BENCH_TASKS_QUICK` : fibonacci, algo, bug_fix (3)
- `BENCH_TASKS_BASE` : api, feature, debug_complex, analysis_explore (4)
- `BENCH_TASKS_REFACTOR` : refactor_split, refactor_complex_class, refactor_algorithmic, extract_class_with_decorators (4)
- `BENCH_TASKS_QUALITY` : fix_subtle_bug, async_conversion (2)
- **Total : 13 tâches**

---

## 🚀 Usage

### Via Makefile (recommandé)

```bash
# Diagnostic
make bench-list           # Lister les tâches
make bench-verify         # Vérifier les tests externes
make bench-summary        # Résumé court

# Bench mono-modèle
make bench-7b             # 7b sur 13 tâches (~30 min)
make bench-14b            # 14b sur 13 tâches (~1h)
make bench-32b            # 32b sur 13 tâches (~1h30, préchargement auto)

# Bench par catégorie
make bench-quick-tasks    # 3 tâches rapides
make bench-refactor       # 4 tâches de refactoring
make bench-quality        # 2 tâches de qualité

# Bench multi-modèles
make bench-multi          # 7b + 14b + 32b (~3h)
make bench-multi-14b      # 7b + 14b (~1h30)
make bench-multi-32b      # 7b + 32b (~2h)

# Bench mono-tâche
make bench-task TASK=refactor_split MODEL=7b

# Rapport
make bench-report         # Tableau comparatif avec énergie

# Nettoyage
make bench-clean          # Supprime TOUS les runs
```

### Options `forge benchmark`

| Option | Description |
|---|---|
| `--mode orch` | Mode orchestrateur |
| `--task TASK_ID` | Cibler une seule tâche |
| `--runs N` | N runs par cellule |
| `--models-config PATH` | Config alternative |
| `-q` | Mode silencieux |

### Sortie

- `report.md` — rapport lisible
- `runs/*.json` — archivage JSON complet
- `runs/current.json` — symlink vers le dernier

---

## 📊 Résultats — Bench 7b sur 13 tâches (2026-10-11)

### Protocole

- **Modèle** : `qwen2.5-coder:7b-instruct`
- **Tâches** : 13 (toutes les tâches valides)
- **Runs** : 1 par tâche
- **Machine** : Debian 12, Ryzen 7600X, RTX 3060 12 GB

### Résultats

| Tâche | 7b | External |
|---|---|---|
| `analysis_explore` | ✅ 0.925 | — |
| `debug_complex` | ✅ 0.933 | — |
| `api` | ✅ 0.933 | — |
| `bug_fix` | ✅ 0.925 | — |
| `feature` | ✅ 0.925 | — |
| `fix_subtle_bug` | ✅ 0.917 | — |
| `refactor_algorithmic` | ✅ 0.917 | — |
| `extract_class_with_decorators` | ✅ 0.913 | — |
| `refactor_split` | ✅ 0.913 | — |
| `refactor_complex_class` | ✅ 0.910 | — |
| `algo` | ✅ 0.908 | — |
| `fibonacci` | ✅ 0.908 | — |
| **`async_conversion`** | ❌ **0.587** | ❌ |

**Moyenne 7b** : **0.893** (12/13 external pass)

---

## 📊 Résultats — Bench multi-modèles (13 tâches, 2026-10-11)

| Modèle | Moyenne | External pass | Énergie totale |
|---|---|---|---|
| `qwen2.5-coder:7b-instruct` | **0.893** | 12/13 | **16.8 Wh** |
| `qwen2.5-coder:14b-instruct-q4_K_M` | 0.761 | 5/8 | 14.5 Wh |
| `qwen2.5-coder:32b-instruct-q4_K_M` | 0.893 | 12/13 | 48.3 Wh |

**Conclusion** : le **7b** offre le même score que le 32b pour
**3× moins d'énergie** et **5× plus rapide**. Recommandé.

---

## 🔋 Mesure de consommation énergétique

### Principe

- **GPU** : via NVML (`nvidia-ml-py`) — mesure en Joules (exacte)
- **CPU** : estimation TDP × temps × facteur de charge (0.7)
- **Mesure englobante** : tout le workflow (LLM + sandbox)

### Limites

- NVML mesure le GPU TOTAL (toutes apps confondues)
- Le CPU est **estimé** (TDP × 0.7)
- Les valeurs ne sont **pas comparables** entre machines

### Résultats 7b

| Tâche | Énergie | Temps |
|---|---|---|
| `refactor_split` | 2.58 Wh | 42s |
| `refactor_complex_class` | 2.18 Wh | 35s |
| `analysis_explore` | 2.76 Wh | 48s |
| `api` | 1.06 Wh | 19s |
| `fibonacci` | 1.07 Wh | 20s |
| ... | ... | ... |
| **TOTAL** | **16.8 Wh** | ~5 min |

**Énergie moyenne par tâche** : ~1.3 Wh.

---

## 🖥️ Recommandation matérielle

| Modèle | Taille | CPU/GPU | Temps/run | Verdict |
|---|---|---|---|---|
| **qwen2.5-coder:7b-instruct** | 4.7 GB | **100% GPU** | ~1 min | 🥇 **Recommandé** |
| qwen2.5-coder:14b-instruct-q4_K_M | 9.0 GB | 100% GPU | ~2 min | 🥈 Alternative |
| qwen2.5-coder:32b-instruct-q4_K_M | 21 GB | **50/50 CPU/GPU** | ~5 min | 🚫 Non viable |

**Config recommandée** : `qwen2.5-coder:7b-instruct` pour le rôle `coding`.

---

## 🐛 Bugs résolus

### #31 — Imports croisés manquants (2026-10-10)

**Symptôme** : tous les modèles scoraient 0.513.

**Cause** : le prompt `refactor_split.json` omettait `from models import User`.

**Fix** : ajouter l'import dans les instructions.

**Résultat** : 0.513 → **0.913** (+0.40).

### #31-bis — Scorer binaire (2026-10-10)

**Fix** : `external_score` granulaire (ratio passed/total).

### #32 — `StepsCleanup` inverse source/target (2026-10-10)

**Symptôme** : les 3 `extract_to_file` échouaient sur `refactor_complex_class`.

**Fix** : ajouter `SOURCE FILE: shapes.py` dans les instructions.

### #33 — Mesure de puissance n'englobait pas le LLM (2026-10-11)

**Symptôme** : `measure_power` retournait 0.3s au lieu de 20s.

**Cause** : `score_workflow` était appelé **avant** que `power_total.total_wh`
ne soit calculé (le `@contextmanager` finalise à la sortie du `with`).

**Fix** : déplacer `score.total_power_wh = power_total.total_wh` **après** le `with`.

**Résultat** : mesure correcte (1.08 Wh / 20s au lieu de 0.01 Wh / 0.3s).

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
# Éditer le bloc "coding_*"
```

**Important** : garder `"role": "coding"` pour le routage.

---

## 📚 Fichiers liés (packages depuis #35)

| Élément | Type | Rôle |
|---|---|---|
| `harness/` | package | Orchestration du bench (7 modules) |
| `scorer/` | package | Calcul du score (7 modules) |
| `sandbox/` | package | Exécution isolée pytest (7 modules) |
| `workflow_orch/` | package | Pipeline AgentOrchestrator (8 modules) |
| `report/` | package | Rendu markdown + alertes (6 modules) |
| `run/` | package | CLI (8 modules) |
| `workflow_llm.py` | module | Workflow LLM direct (découpé en place) |
| `power_monitor.py` | module | Mesure énergie (NVML + TDP) |
| `tasks/*.json` | data | Définition des tâches (13) |
| `tasks/external_tests/*.py` | data | Vérité terrain |
| `scripts/bench_compare.py` | script | Comparaison des runs |

---

## 🔗 Voir aussi

- `docs/BUGS.md` — bugs connus (#31, #32, #33, #35)
- `docs/QUALITY.md` — quality gate + politique xenon (0 bloc C)
- `docs/CHANGELOG.md` — historique
- `docs/BENCHMARK_AGENTIC.md` — benchmark agentique (détails)
- `README.md` — vue d'ensemble

---

## 🎯 Prochaines étapes

- **Bench complet 3 modèles** (7b + 14b + 32b) sur 13 tâches
- **Comparaison énergétique** : 7b vs 14b vs 32b (déjà initiée)
- **Documenter** la discrimination entre les modèles
- **Dette #34** : `async_conversion` échoue sur le 7b (limite du modèle)
- **Mini-bench de validation** post-#35 (voir dette ouverte)
