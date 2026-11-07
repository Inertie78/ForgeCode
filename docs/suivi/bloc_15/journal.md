# Bloc 15 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 15.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-07 | 1. E2E scenarios | ✅ terminé | 4 scénarios E2E + 1 xfail strict (bug documenté) |
| — | 2. Coverage + bench | à démarrer | — |
| — | 3. CI GitHub Actions | à démarrer | — |
| — | 4. Makefile + TESTING.md | à démarrer | — |

---

## Décisions prises en cours de route

### Chantier 1 — E2E scenarios

**Contexte** : le chantier prévoyait 5 scénarios E2E. Après
implémentation et confrontation aux logs réels du pipeline,
4 scénarios ont été retenus et 1 a été retiré.

#### Décision 1 — Scénario 3 (échec edit → rollback) retiré

**Raison** : le pipeline actuel n'offre **aucun mécanisme
déterministe** pour faire échouer un edit sans utiliser
`ctx.force_ast_error = True` :

- `write_file` a une heuristique « safe local edit » qui
  accepte les petits overwrites même sans
  `force_overwrite=True` (vérifié par log :
  `[WRITE_FILE] Safe local edit on existing file: ... the
  write is accepted`).
- `prepare_plan` **réécrit** les paths `ast_edit` vers le
  dernier fichier édité, rendant impossible un `ast_edit`
  sur fichier manquant.
- `dispatch_edit` avec `tool` inconnu est corrigé par
  `prepare_plan` qui le remplace par `write_file`.

Le seul mécanisme fiable (`force_ast_error`) est **déjà
couvert** par `tests/e2e/test_pipeline_rollback.py`. Le
dupliquer affaiblirait la suite.

**Action future** : ajouter `ctx.force_edit_error = True`
au pipeline pour permettre des tests E2E exhaustifs. À
planifier dans un bloc ultérieur (bloc 24 ou 30).

#### Décision 2 — Scénario 5 conservé en `xfail(strict=True)`

**Raison** : le pipeline actuel **n'applique pas** le verdict
reviewer. `handle_review_step` calcule bien
`ctx.metadata["reviewer_verdict"]`, mais
`planner_flow.execution_result.handle_review` lit
`meta_exec["review_result"]` qui n'est jamais alimenté.
Voir Bug 1 ci-dessous.

**Choix** : documenter le comportement **attendu** via
`xfail(strict=True)`. Quand le bug sera fixé, le test
deviendra vert et `strict=True` nous forcera à retirer le
marqueur.

---

## Bugs identifiés (hors scope chantier 1, à traiter ultérieurement)

### Bug 1 (majeur) — Reviewer verdict non appliqué par le pipeline

**Symptôme** : un reviewer qui rejette
(`{"approve": false, "issues": [...]}`) n'arrête pas le
pipeline. Le plan se termine comme si la review était
approuvée.

**Cause** : `handle_review_step` enregistre le verdict dans
`ctx.metadata["reviewer_verdict"]`, mais
`planner_flow.execution_result.handle_review` lit
`meta_exec["review_result"]` — clé qui n'est jamais remplie.

**Impact** : le mécanisme de review est **inopérant** en
production.

**Documenté par** : `tests/e2e/test_scenario_reviewer_reject.py`
(`xfail(strict=True)`).

**Priorité** : haute (fonctionnalité de sécurité).

### Bug 2 (mineur) — `edit_failed` non fiable dans `meta` retourné

**Symptôme** : `meta["edit_failed"]` peut être absent
(`None`) ou incorrect après `handle_with_meta`, malgré sa
présence dans `exec_ctx.meta`.

**Cause probable** : `merge_meta` (dans
`planner_flow/metadata.py`) ne propage pas toutes les clés.

**Impact** : impossible de tester `edit_failed` de manière
fiable dans les E2E. Contourné en n'assertant pas sur cette
clé.

**Priorité** : basse (contourné).

### Bug 3 (mineur) — `prepare_plan` réécrit les paths `ast_edit`

**Symptôme** : un step `ast_edit / path=missing.py` est
réécrit avec `path=<dernier fichier édité>`. Le tool
s'exécute sur un fichier existant avec un symbole absent →
succès silencieux.

**Impact** : impossible de tester un `ast_edit` sur fichier
manquant.

**Priorité** : basse (comportement peut-être intentionnel).

---

## Blocages rencontrés

### Hang cumulatif pytest (hors scope bloc 15)

**Statut** : déjà acté hors scope bloc 15.

`--forked` reste dans `pyproject.toml` (`addopts`). Le fix
est reporté à un bloc ultérieur (identifié comme dette
technique depuis le bloc 10).

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | ~2h (analyse pipeline + 5 itérations de tests) |
| LOC ajoutées | ~440 (dont ~200 de fake LLM local) |
| Tests ajoutés | 4 passed + 1 xfailed = 5 nouveaux fichiers |
| Tests supprimés | 0 |
| Commits | 1 (à venir) |
