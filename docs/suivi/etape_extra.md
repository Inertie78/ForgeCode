# Étapes extra — Vision long terme

**Document directionnel** — ne pas traiter comme une spécification.

Ce document capture les **intentions** pour les phases au-delà de la Phase 5.
Il est volontairement **haut niveau** : les détails d'implémentation seront
redéfinis au moment de l'attaque, car l'architecture aura évolué entre-temps.

**Dernière mise à jour** : 2026-10-13 (session Dette #35 + Xenon B partout).

---

## Contexte

ForgeCode est aujourd'hui capable de :

- Recevoir un workspace **mono-fichier** (`solution.py`)
- Générer un plan (`planner`), l'exécuter (`executor`)
- Déclencher automatiquement `architect` (>8 steps), `analysis` (ambigu),
  `debugger` (échec test), `reviewer` (après edit)
- Valider par **tests externes** (`sandbox.py` → pytest)

Ce qui **manquait** pour tenir la promesse d'un « Claude Code maison » :

- **Multi-fichiers réel** : le LLM ne peut pas créer/split/refactoriser
  en plusieurs fichiers dans le benchmark
- **Validation qualité** : `pylint` et `xenon` ne sont **pas** intégrés
  à l'orchestrateur
- **Boucle qualité** : le reviewer valide le **patch**, pas la **qualité
  globale** du code produit
- **Benchmark qualité** : aucun test ne valide que ForgeCode améliore
  réellement la qualité (lint, complexité) d'un projet

→ **Tous ces points sont désormais résolus** (voir Étape 3 ci-dessous).

---

## Étape 3 — Phase B — Refactoring + qualité

**Statut** : ✅ **Terminée le 2026-10-10** (v0.8.1)

**Effort réel** : ~10h réparties en 3 sessions (Phase B pure,
`extract_to_file`, `auto_refactor`)

### Livrables (16 commits)

| Palier | Commit | Livrable |
|---|---|---|
| P1 | `8586bb1` | Tool `run_pylint` (JSON structuré) |
| P2 | `6a8cd31` | Tool `run_xenon` (radon cc --json) |
| P3 | `c9e872f` | `QualityGateConfig` (3 modes) |
| P4 | `afa3bd1` | Quality gate + intégration pipeline patch |
| P5 | `fb3eaa6` | Tâche `refactor_split` (monolithe → 3 fichiers) |
| P6 | `8ffc1be` | Dimension qualité dans le scorer (25% opt-in) |
| P7 | `57b77cb` | Rapport enrichi (alertes 🔴🟡 + colonnes) |
| P8 | `665527e` | Documentation Phase B |
| P8b | `54c21cf` | README (lien QUALITY.md) |
| #24a | `319b424` | Tool `extract_to_file` |
| #24b | `30e61a8` | Prompt planner DECISION GRAMMAR |
| #24c | `5a954cb` | StepsCleanup filet de sécurité |
| #25 | `5d6bdc5` | Scoring multi-fichiers |
| #26 | `f2122cb` | Quality gate sur `extract_to_file` |
| #28 | `77fc2a0` | Prompt refactoring |
| #28-C | `5c8026f` | Tool `auto_refactor` |
| #29/30 | `06d235d` | auto_refactor v2 (récursif + normalize) |
| #29/30b | `71b8cc9` | Tests + boucle récursive |

**Résultat** : pylint 10.00/10 · pyright 0 · **2592 tests**
(+271 vs v0.7.4)

**Voir** : `docs/QUALITY.md` pour le guide complet.

### Dettes résiduelles (mises à jour 2026-10-13)

Les micro-dettes `#29-bis` et `#30-bis` ont été **résolues** en v0.8.2
(2026-10-10) via le pattern « régions » et l'activation systématique
de `normalize=true`.

Dettes **réellement ouvertes** :

- **#32-bis** — Fix propre `StepsCleanup` source/target
  (distinguer cascade vs extraction multiple) — 30-60 min
- **#31-bis** — `quality_metrics` non alimentées dans le bench
  (poids `QUALITY=0.25` inactif) — 2h
- **#10** — Pre-commit `end-of-file-fixer` boucle sur `CHANGELOG.md`
  — 15 min
- **#29-ter** — Redondance des setups hérités dans `auto_refactor`
  (acceptable, non bloquant) — 2h
- **#34** — `async_conversion` échoue sur le 7b (limite modèle)

### 3.1 — Diagnostic préalable — ✅ Fait

Le diagnostic a été mené **de facto** lors des sessions v0.8.1 :

- ✅ Le LLM peut créer de nouveaux fichiers via `write_file`
- ✅ Le sandbox copie tous les `.py` du workspace dans le tmpdir
  (`extra_files` propagés)
- ✅ `find_all_files_in_workspace` trouve **tous** les .py
- ✅ Le scorer agrège plusieurs fichiers (`_format_multi_files_for_scoring`)

### 3.2 — Tools `run_pylint` + `run_xenon` — ✅ Fait

Voir `docs/QUALITY.md`. Décisions verrouillées :

- **2 tools séparés** (pas de `run_quality_checks` monolithique)
- **radon cc --json** pour xenon (parsing plus fiable que xenon CLI)
- **JSON structuré** pour pylint (`--output-format=json2` depuis pylint 4.x)
- **Seuils config** via `QualityGateConfig` (env `FORGECODE_QUALITY_*`)

### 3.3 — Reviewer enrichi — ✅ Fait

Le quality gate est intégré dans :

- `PatchPipeline._review_and_decide` (patches classiques)
- `ExtractToFileHandler.run` (fichiers extraits)
- `AutoRefactorHandler.run` (fichiers refactorés)

**Modes** : `off` / `warn` (défaut) / `strict`.

**Motif de rejet** (mode strict) — exemple :

> REJECTED: pylint score 9.8 (seuil 10.0)
> - too-many-locals: foo.py:42
> - missing-docstring: bar.py:12

### 3.4 — Mémoires — ⏸️ Non bloquant

**Statut** : ⏸️ À faire plus tard.

**Décision** : les mémoires **ne sont PAS un pré-requis** pour
Phase B v1. La config `QualityGateConfig` (env) suffit pour gérer
les seuils et exceptions.

**À faire plus tard** : permettre à ForgeCode de mémoriser :

- Les décisions d'architecture prises entre sessions
- Les exceptions qualité acceptées (lien avec `docs/QUALITY.md`)
- Les préférences de l'utilisateur (seuils, conventions)

### 3.5 — Nouvelle dette : #22 — ✅ Fermée

Voir `docs/BUGS.md`.

---

## Étape 4 — Benchmark qualité

**Statut** : 🟡 **Partiellement réalisée** (via Phase B)

**Effort réel** : ~4h (intégré dans Phase B)

### 4.1 — Dimension de scoring — ✅ Fait

**Sans `expected.quality`** :

- 40% tests externes
- 40% sandbox (tests LLM)
- 10% tests count
- 5% naming
- 5% types

**Avec `expected.quality`** :

- 30% tests externes
- 30% sandbox
- **25% qualité** (pylint + xenon)
- 5% tests count
- 5% naming
- 5% types

**Régression** : non pénalisée en v1, juste reportée
(`quality_delta`).

### 4.2 — Tâche `refactor_split` — ✅ Fait

Voir `tasks/refactor_split.json`.

**Critères objectifs** :

- `pylint models.py utils.py main.py` → ≥ 10/10 chacun
- `xenon --max-absolute B` → 0 bloc hors seuil
- Tests externes → 100% passed

**Résultat actuel** (bench v26) :

- Score : **0.86**
- 4 fichiers créés, plan complet
- **Aucune alerte**
- `models.py` : pylint 9.81 (1 warning `superfluous-parens` résiduel)
- `utils.py` : pylint 10.0 ✅
- `_is_valid_check` reste en cc=11 (dette #29-bis)

### 4.3 — Rapport enrichi — ✅ Fait

Voir `docs/QUALITY.md`.

**Affiché** :

- `quality_metrics` (pylint_before/after/delta, xenon_rank)
- `quality_regression` 🔴
- `complexity_introduced` 🟡
- `quality_improved` 🟢
- Colonnes `Pylint Δ` + `Régressions` dans le résumé par spec

### 4.4 — Alertes qualité — ✅ Fait

- 🔴 **Régression qualité** (pylint baisse de > 0.5)
- 🟡 **Complexité introduite** (nouveau bloc > B)

---

## Étape 5 — Dette technique + Xenon B partout

**Statut** : ✅ **Terminée le 2026-10-13** (v0.8.6 implicite)

**Effort réel** : ~6h réparties en 1 session longue

### 5.1 — Objectif

Ramener tous les blocs sous le rank B (`xenon --max-absolute B`) et
splitter les fichiers > 500 LOC. Fermer la dette #35.

### 5.2 — Résultat

| Métrique | Avant | Après |
|---|---|---|
| Blocs C (xenon) | 19 | **0** |
| Tests | 2611 | 2611 |
| Pylint | 10.00/10 | 10.00/10 |

`make complexity` passe pour la première fois sans aucune erreur.

### 5.3 — Livrables

**16 fichiers refactorés** (dont 10 hors périmètre initial) :

- **9 packages créés** (30+ sous-modules) :
  `benchmarks/agentic/{report,scorer,workflow_orch,harness,run,sandbox}/`,
  `benchmarks/simple/scorer/`,
  `tools/system/auto_refactor/analyzer/`,
  `agents/orchestrator/planner_flow/steps_cleanup/`.
- **7 fichiers découpés en fonctions** :
  `workflow_llm.py`, `ranking/run.py`, `simple/harness.py`,
  `simple/report.py`, `reviewer_strict.py`, `system_commands.py`,
  `auto_refactor/splitter.py`.

### 5.4 — Pièges rencontrés (réutilisables)

1. **Imports de privés par les tests** : réexport dans `__init__.py`.
2. **Patches `unittest.mock` cassés par le split** : adapter le chemin
   vers le sous-module où le nom est utilisé.
3. **Chemins relatifs `Path(__file__)`** : `.parent.parent` après split.
4. **Nommage pytest** : éviter `tests.py`, `tests_*.py` (préférer
   `generator.py`, `normalization.py`).

### 5.5 — Commits

`cbda603` → `4994ffd` (16 commits de refactoring).

---

## Ce qui viendra **après** l'Étape 5

À titre indicatif (pas engageant) :

- **#32-bis — Fix propre `StepsCleanup`** source/target (30-60 min)
- **#31-bis — `quality_metrics`** alimentées dans le bench (2h)
- **#10 — Pre-commit** `end-of-file-fixer` (15 min)
- **Phase C — Mémoires persistantes** : contexte entre sessions,
  apprentissage des préférences utilisateur
- **Phase D — Plugins** : architecture pour étendre ForgeCode
- **Phase E — Packaging PyPI** : distribution officielle
- **Phase F — Multi-utilisateurs** : sessions partagées, collaboration

---

## Ordre d'attaque recommandé (mis à jour 2026-10-13)

1. **[FAIT]** Phase A — multi-fichiers minimal
2. **[FAIT]** Stabilisation Phase 5 (#20, #21)
3. **[FAIT]** Phase B — tools lint/xenon + quality gate
4. **[FAIT]** Tool `extract_to_file` + scoring multi-fichiers
5. **[FAIT]** Tool `auto_refactor` + `StepsCleanup`
6. **[FAIT]** Micro-dettes #29-bis + #30-bis (v0.8.2)
7. **[FAIT]** Split des fichiers > 500 LOC + Xenon B partout (#35)
8. **[ENSUITE]** Bench manuel multi-modèles sur `refactor_split`
   (mini-bench de validation)
9. **[ENSUITE]** Micro-dettes : #32-bis, #31-bis, #10
10. **[APRÈS]** Mémoires persistantes

**Règle d'or** : ne **pas** sauter d'étape. Chaque phase **débloque**
la suivante.

---

## Notes pour la session future

Quand tu attaqueras ce document :

1. **Lis d'abord** `docs/BUGS.md` et `docs/QUALITY.md` (état actuel)
2. **Vérifie** que les pré-requis sont bien faits
3. **Actualise** ce document : l'architecture aura évolué
4. **Ne pas** implémenter directement ce document — il est **directionnel**
5. **Créer** une dette ciblée dans `BUGS.md` pour chaque étape attaquée

---

## Historique

- **2026-10-13** : **Étape 5 terminée** (dette #35). Chantier « Xenon B
  partout ». 16 fichiers refactorés, 9 packages créés, **19 blocs C → 0**.
  `make complexity` passe pour la première fois sans erreur. 2611 tests,
  pylint 10.00/10. Commits `cbda603` → `4994ffd`.
- **2026-10-11** : v0.8.5 — mesure énergétique (NVML + TDP CPU) +
  13 tâches valides. Dette #33 résolue (mesure englobe le LLM).
- **2026-10-10** : **Phase B terminée** (v0.8.1). Tools `run_pylint`
  + `run_xenon` + `QualityGateConfig` + quality gate intégré.
  Tool `extract_to_file` pour création multi-fichiers. Tool
  `auto_refactor` pour split déterministe. Filet de sécurité
  `StepsCleanup` contre les LLM qui routent mal les tools. Scoring
  multi-fichiers. 2592 tests (+271), 0 régression. 2 micro-dettes
  résiduelles (#29-bis, #30-bis).
- **2026-10-10 (suite)** : v0.8.2 — #29-bis et #30-bis résolues
  (pattern régions + normalize systématique).
- **2026-10-04** : création initiale. Vision long terme après Phase 5.
  Bloqué par : stabilisation Phase 5, mémoires, résolution dettes
  #20-#21.
