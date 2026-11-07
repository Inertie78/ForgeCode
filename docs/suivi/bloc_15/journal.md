# Bloc 15 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 15.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-07 | 1. E2E scenarios | ✅ terminé | 4 scénarios E2E + 1 xfail strict (bug documenté) |
| 2026-11-07 | 2. Coverage + bench | ✅ terminé | pytest-cov + bench régression + baseline JSON ; coverage bloquée à 25% par `--forked` |
| — | 3. CI GitHub Actions | à démarrer | — |
| — | 4. Makefile + TESTING.md | à démarrer | — |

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

### Dette 1 — Hang cumulatif pytest (`--forked`)

**Statut** : déjà acté hors scope bloc 15.

`--forked` reste dans `pyproject.toml` (`addopts`). Le fix est reporté à un bloc ultérieur (identifié comme dette technique depuis le bloc 10).

**Impact secondaire** : bloque la mesure de coverage à ~25% au lieu de ~60-70% (cf. Décision 3).

**Bloc cible probable** : bloc 17 (Performance & Scaling) ou dédié.

### Dette 2 — Formateur Markdown de l'IDE

**Symptôme** : ce `journal.md` a été reformaté (paragraphes multi-lignes → lignes uniques) par un formateur Markdown côté IDE.

**Impact** : purement cosmétique. Le contenu est intact.

**Action** : vérifier si un `format on save` Markdown est actif dans l'IDE et, le cas échéant, l'exclure pour `docs/suivi/**/*.md` (sinon ce diff reviendra à chaque run).

**Priorité** : très basse.

---

## Métriques

| Métrique | Chantier 1 | Chantier 2 | Cumul |
|----------|------------|------------|-------|
| Temps total | ~2h | ~1h | ~3h |
| LOC ajoutées | ~440 | ~310 | ~750 |
| Tests ajoutés | 4 passed + 1 xfailed | 0 | 4 + 1 xfail |
| Tests supprimés | 0 | 0 | 0 |
| Commits | 1 (`c8fab4f`) | 1 (à venir) | 2 |
