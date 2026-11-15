# Bloc 15 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 15.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-07 | 1. E2E scenarios | ✅ terminé | 4 scénarios E2E + 1 xfail strict (bug documenté) |
| 2026-11-07 | 2. Coverage + bench | ✅ terminé | pytest-cov + bench régression + baseline JSON ; coverage bloquée à 25% par `--forked` |
| 2026-11-08 | 3. CI GitHub Actions | ✅ terminé | Python 3.11, `-n auto`, `--gc-every 5`, `no_xdist` ; suite à 3207 passed, 5 skipped, 1 xfailed en ~22s |
| 2026-11-08 | 4. Makefile + TESTING.md | ✅ terminé | Makefile (test, lint, typecheck, complexity, coverage, bench, ci) + TESTING.md (stratégie, marqueurs, dépannage) |

---

## Décisions prises en cours de route

### Chantier 1 — E2E scenarios

**Contexte** : le chantier prévoyait 5 scénarios E2E. Après implémentation et confrontation aux logs réels du pipeline, 4 scénarios ont été retenus et 1 a été retiré.

#### Décision 1 — Scénario 3 (échec edit → rollback) retiré

**Raison** : le pipeline actuel n'offre **aucun mécanisme déterministe** pour faire échouer un edit sans utiliser `ctx.force_ast_error = True` :

- `write_file` a une heuristique « safe local edit » qui accepte les petits overwrites même sans `force_overwrite=True` (vérifié par log : `[WRITE_FILE] Safe local edit on existing file: ... the write is accepted`).
- `prepare_plan` **réécrit** les paths `ast_edit` vers le dernier fichier édité, rendant impossible un `ast_edit` sur fichier manquant.
- `dispatch_edit` avec `tool` inconnu est corrigé par `prepare_plan` qui le remplace par `write_file`.

Le seul mécanisme fiable (`force_ast_error`) est **déjà couvert** par `tests/e2e/test_pipeline_rollback.py`. Le dupliquer affaiblirait la suite.

**Action future** : ajouter `ctx.force_edit_error = True` au pipeline pour permettre des tests E2E exhaustifs. À planifier dans un bloc ultérieur (bloc 24 ou 30).

#### Décision 2 — Scénario 5 conservé en `xfail(strict=True)`

**Raison** : le pipeline actuel **n'applique pas** le verdict reviewer. `handle_review_step` calcule bien `ctx.metadata["reviewer_verdict"]`, mais `planner_flow.execution_result.handle_review` lit `meta_exec["review_result"]` qui n'est jamais alimenté. Voir Bug 1 ci-dessous.

**Choix** : documenter le comportement **attendu** via `xfail(strict=True)`. Quand le bug sera fixé, le test deviendra vert et `strict=True` nous forcera à retirer le marqueur.

### Chantier 2 — Coverage + bench régression

#### Décision 3 — Coverage mesurée à 25% : chiffre non représentatif

**Symptôme** : `pytest-cov` rapporte `TOTAL 25%` alors que la suite a 3212 tests verts et que des fichiers massivement testés (ex. `tools/system/write_file.py`, `executor/errors/edit_error_detector.py`) apparaissent à 11-50%.

**Cause** : `--forked` (workaround du hang cumulatif) exécute chaque test dans un processus fils. `pytest-cov` ne comptabilise pas les lignes exécutées dans les forks. Le chiffre 25% **sous-estime massivement** la couverture réelle.

**Décision** : garder `fail_under = 0` dans `pyproject.toml`, **ne pas activer le seuil 80%** tant que `--forked` est présent. Ajouter une note explicite dans `pyproject.toml` (au-dessus de `[tool.coverage.run]`) et dans ce journal.

**Action future** : le seuil 80% deviendra activable **après retrait de `--forked`** (dette technique documentée ci-dessous). La valeur attendue après retrait est ~60-70% selon les premiers fichiers mesurés.

#### Décision 4 — `bench_tests.py` mesure le temps, pas la qualité

**Raison** : `scripts/bench_compare.py` et `scripts/bench_verify.py` mesurent la **qualité** des modèles LLM (scores, énergie) et la **validité des fixtures** de benchmark. Ce sont des benchmarks **fonctionnels**. `bench_tests.py` mesure la **performance de la suite de tests** (régression de temps). **Aucun chevauchement.**

**Décision** : `bench_tests.py` est un nouveau script autonome. Les 3 scripts existants (`bench_compare`, `bench_verify`, `run_tests.sh`) sont **inchangés**.

#### Décision 5 — `bench_history.json` versionné

**Raison** : l'historique des temps d'exécution est utile pour (a) comparer les runs dans le temps sur une machine donnée, (b) alimenter la CI (chantier 3) avec une baseline. Ce n'est pas un artefact généré, c'est une **métrique de qualité versionnée**.

**Décision** : `scripts/bench_history.json` est versionné (pas dans `.gitignore`).

### Chantier 3 — CI GitHub Actions

#### Décision 6 — Python 3.11 partout, 3.12 différé

**Contexte** : le projet local tourne en Python 3.11.2 (`.venv`). La CI était en 3.12, mais `--forked` (via `pytest-forked`) est instable sous 3.12 (exit 3, processus fils crashés). Le commit `ca0489b` avait retiré `--forked` de la CI pour cette raison, mais laissé la CI en 3.12 → OOM à 73% (torch chargé sans isolation).

**Décision** : aligner la CI sur le local, **Python 3.11**, et retirer `--forked` partout (local + CI). L'isolation mémoire est assurée par `pytest-xdist` (`-n auto`), pas par `--forked`.

**Raison** : `pytest-forked` est en maintenance minimale, instable sous 3.12, et `fork()` + threads (torch) est dangereux. `pytest-xdist` fait le même travail (isolation par processus) de façon plus fiable et plus rapide.

**Action future** : migration 3.12 à planifier quand `pytest-forked` sera stable sous 3.12, ou quand torch sera complètement lazy. En attendant, 3.11 est la version de référence.

#### Décision 7 — `-n auto` + `--gc-every 5` comme stratégie anti-OOM

**Contexte** : sans `--forked`, la suite complète en un seul processus pytest atteint un `MemoryError` à 73% (torch ~500 MB chargé par les tests SBERT/embedding, non libéré). Le problème n'est pas la RAM système (64 Go disponibles), mais l'accumulation d'objets dans un processus unique.

**Décision** : utiliser `pytest-xdist` (`-n auto`) pour distribuer les tests dans plusieurs processus, **et** `pytest-gc-steward` (`--gc-every 5`) pour forcer un `gc.collect()` tous les 5 tests. Le GC libère les références circulaires des `MagicMock`/`AsyncMock` avant qu'elles ne saturent la mémoire du worker.

**Raison** : `-n auto` seul ne suffit pas (un worker peut accumuler assez de mocks pour OOM). `--gc-every 5` seul ne suffit pas (un processus unique accumule trop). Les deux ensemble résolvent le problème : xdist isole la mémoire par processus, gc-steward libère les cycles dans chaque worker.

**Coût** : ~22s pour la suite complète (3207 tests), contre ~48s avec `gc.collect()` après chaque test. Négligeable.

#### Décision 8 — `hardware.py` import lazy de torch

**Contexte** : `forgecode/models/core/hardware.py` importait `torch` au niveau module. Tout import de `forgecode.cli.app` (utilisé par `tests/cli/test_memory.py`, entre autres) chargeait torch (~500 MB) dès la collecte pytest, avant même le premier test.

**Décision** : rendre l'import de torch **lazy** (dans `_import_torch()`, appelé par `detect_hardware()`). torch n'est chargé qu'à l'appel de `detect_hardware()`, pas à l'import du module.

**Raison** : c'est le vrai fix (supprimer la cause), pas un contournement (stub dans les tests). Cohérent avec les imports lazy déjà en place pour `ollama`, `llama_cpp` et `sentence_transformers`.

#### Décision 9 — Retrait des stubs `sentence_transformers` des tests

**Contexte** : plusieurs tests (`test_context_ranking_sbert.py`, `test_embedding.py`, `test_memory.py`, `test_selector.py`, `test_task_router.py`) avaient des stubs `sentence_transformers` pour éviter de charger torch. Ces stubs étaient des contournements du problème `hardware.py`.

**Décision** : retirer tous les stubs. Une fois `hardware.py` corrigé (import lazy), les stubs sont inutiles. Les tests redeviennent propres, sans béquille.

**Raison** : les stubs cassaient `importlib.util.find_spec()` (MagicMock sans `__spec__`), et masquaient le vrai problème. Le fix à la source (lazy import) est plus propre et plus maintenable.

#### Décision 10 — `@pytest.mark.no_xdist` pour les tests qui manipulent des `rlimit`

**Contexte** : `tests/sandbox/test_process_limits.py::TestApplyLimits::test_does_not_raise` et `TestMakePreexec::test_preexec_is_inert_when_called_directly` appellent `apply_limits()` ou `preexec()`, qui appliquent `RLIMIT_CPU`, `RLIMIT_AS` et `RLIMIT_FSIZE` au processus courant. Dans un worker xdist, ces limites persistent après le test et peuvent tuer le worker (node down).

**Décision** : marquer **tous** les tests de `TestApplyLimits` et `TestMakePreexec` `@pytest.mark.no_xdist`. Ils sont skippés quand xdist est actif (`-n auto`), et exécutés en série (`-n 0`). Le skip est implémenté dans `tests/sandbox/conftest.py` via `config.getoption("numprocesses")`.

**Raison** : c'est une catégorie officielle de test (comme `integration`), justifiée par le fait que le test modifie des ressources globales au processus. Ce n'est pas une béquille, c'est une classification.

#### Décision 11 — Refactoring des 4 fonctions xenon rank C

**Contexte** : `make ci` échouait sur xenon (`--max-absolute B`) à cause de 5 blocs en rank C :
- `dependency_mapper.py::DependencyMapper` et `::build`
- `memory.py::prune`
- `permissions.py::check`
- `security_logs.py::_infer_reason`

**Décision** : refactorer chaque fonction en sous-fonctions pour passer de C à A/B, **sans changer le comportement**.

- `DependencyMapper.build` → `_build_index`, `_collect_edges`, `_detect_cycles_from_edges`.
- `PermissionManager.check` → `_check_preconditions`, `_check_path_segment`, `_check_operation_flag`.
- `_infer_reason` → table déclarative `_REASON_TABLE` (un seul `for`, pas de branches).
- `prune` → `_validate_prune_args`, `_collect_prune_ids`, `_prune_by_keep_last`, `_prune_by_older_than`, `_parse_created_at`.

**Résultat** : xenon `--max-absolute B` passe sans erreur. Aucun changement de comportement (mêmes tests, mêmes assertions).

#### Décision 12 — `pytest.importorskip()` pour les extras non installés en CI

**Contexte** : en CI, `pip install -e ".[dev]"` n'installe ni `sentence_transformers` (`[semantic]`), ni `torch` (`[gpu]`), ni `ollama` (`[ollama]`). Les tests `test_embedding.py`, `test_context_ranking_sbert.py`, `test_ollama_model.py`, `test_selector.py` échouaient avec `ModuleNotFoundError` ou `RuntimeError`.

**Décision** : ajouter `pytest.importorskip()` **au niveau module** dans ces 4 fichiers, avant les imports de production. Le fichier entier est skippé si l'extra est absent.

**Raison** : c'est la solution standard, documentée, et plus fiable que le mécanisme `_OPTIONAL_EXTRAS` du `conftest.py` racine (qui ne voit pas les imports lazy).

---

## Bugs identifiés (hors scope chantier 1/2, à traiter ultérieurement)

### Bug 1 (majeur) — Reviewer verdict non appliqué par le pipeline

**Symptôme** : un reviewer qui rejette (`{"approve": false, "issues": [...]}`) n'arrête pas le pipeline. Le plan se termine comme si la review était approuvée.

**Cause** : `handle_review_step` enregistre le verdict dans `ctx.metadata["reviewer_verdict"]`, mais `planner_flow.execution_result.handle_review` lit `meta_exec["review_result"]` — clé qui n'est jamais remplie.

**Impact** : le mécanisme de review est **inopérant** en production.

**Documenté par** : `tests/e2e/test_scenario_reviewer_reject.py` (`xfail(strict=True)`).

**Priorité** : haute (fonctionnalité de sécurité).

### Bug 2 (mineur) — `edit_failed` non fiable dans `meta` retourné

**Symptôme** : `meta["edit_failed"]` peut être absent (`None`) ou incorrect après `handle_with_meta`, malgré sa présence dans `exec_ctx.meta`.

**Cause probable** : `merge_meta` (dans `planner_flow/metadata.py`) ne propage pas toutes les clés.

**Impact** : impossible de tester `edit_failed` de manière fiable dans les E2E. Contourné en n'assertant pas sur cette clé.

**Priorité** : basse (contourné).

### Bug 3 (mineur) — `prepare_plan` réécrit les paths `ast_edit`

**Symptôme** : un step `ast_edit / path=missing.py` est réécrit avec `path=<dernier fichier édité>`. Le tool s'exécute sur un fichier existant avec un symbole absent → succès silencieux.

**Impact** : impossible de tester un `ast_edit` sur fichier manquant.

**Priorité** : basse (comportement peut-être intentionnel).

---

## Dettes techniques

### Dette 1 — ~~Hang cumulatif pytest (`--forked`)~~ → **RÉSOLUE (chantier 3)**

**Statut** : résolue. `--forked` a été retiré partout (local + CI). Remplacé par `pytest-xdist` (`-n auto`) + `pytest-gc-steward` (`--gc-every 5`).

**Impact secondaire résolu** : la mesure de coverage n'est plus bloquée par `--forked`. Le seuil 80% pourra être activé dans un bloc ultérieur, une fois la couverture réelle mesurée (probablement ~60-70%).

**Bloc cible** : la mesure de coverage réelle pourra être faite au bloc 16 ou 17.

### Dette 2 — Formateur Markdown de l'IDE

**Symptôme** : ce `journal.md` a été reformaté (paragraphes multi-lignes → lignes uniques) par un formateur Markdown côté IDE.

**Impact** : purement cosmétique. Le contenu est intact.

**Action** : vérifier si un `format on save` Markdown est actif dans l'IDE et, le cas échéant, l'exclure pour `docs/suivi/**/*.md` (sinon ce diff reviendra à chaque run).

**Priorité** : très basse.

---

## Métriques

| Métrique | Chantier 1 | Chantier 2 | Chantier 3 | Chantier 4 | Cumul |
|----------|------------|------------|------------|------------|-------|
| Temps total | ~2h | ~1h | ~4h | ~1h | ~8h |
| LOC ajoutées | ~440 | ~310 | ~250 (nettoyage + refactoring) | ~250 (Makefile + TESTING.md) | ~1250 |
| Tests ajoutés | 4 passed + 1 xfailed | 0 | 0 | 0 | 4 + 1 xfail |
| Tests supprimés | 0 | 0 | 0 | 0 | 0 |
| Tests skipped (no_xdist) | 0 | 0 | 5 | 0 | 5 |
| Commits | 1 (`c8fab4f`) | 1 | 4 (`ca0489b`, `e7d832a`, `a8e6420`, `2c27649`) | 1 (à venir) | 7 |

---

## État final du bloc 15 (chantiers 1-4)

| Élément | État |
|---|---|
| `hardware.py` import lazy de torch | ✅ |
| Stubs `sentence_transformers` retirés | ✅ |
| `--forked` supprimé partout (local + CI) | ✅ |
| `-n auto` dans `addopts` et la CI | ✅ |
| `pytest-gc-steward` + `--gc-every 5` | ✅ |
| `@pytest.mark.no_xdist` sur les tests rlimit | ✅ |
| `pytest.importorskip()` dans les 4 fichiers | ✅ |
| 4 fonctions refactorées pour xenon B | ✅ |
| Makefile (test, lint, typecheck, complexity, coverage, bench, ci) | ✅ |
| TESTING.md (stratégie, marqueurs, dépannage) | ✅ |
| `pytest -q` local | ✅ 3207 passed, 5 skipped, 1 xfailed, ~22s |
| pyright | ✅ 0 erreur |
| pylint | ✅ 10.00/10 |
| xenon | ✅ 0 erreur (B) |
| CI 3.11 verte | ✅ (vérifiée le 2026-11-08) |

---

## Prochaines étapes

1. **Bloc 16 ou 17** : mesure de coverage réelle (après retrait de `--forked`), activation du seuil 80% si pertinent.
2. **Bloc ultérieur** : fix du Bug 1 (reviewer verdict non appliqué), priorité haute.
3. **Bloc ultérieur** : ajout de `ctx.force_edit_error = True` pour des E2E exhaustifs.
4. **Bloc ultérieur** : simplification des 5 fonctions xenon C (déjà faites au chantier 3, mais à vérifier dans le temps).
