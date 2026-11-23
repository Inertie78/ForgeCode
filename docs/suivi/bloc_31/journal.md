# Bloc 31 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 31.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-22 | 1. Plan + plan() | ✅ terminé | Commit `96b10e6` |
| — | 2. revise() + orchestrateur | à démarrer | dépend du chantier 1 |

---

## Décisions prises en cours de route

### D1 — `list` vs `tuple` dans `PlanStep`/`Plan`

`PlanStep` et `Plan` sont `frozen=True` mais portent des champs
collection. Un `frozen` dataclass avec `list[str]` reste mutable
via la liste. **Décision** : utiliser `tuple[str, ...]` partout,
cohérent avec `ProjectSummary` qui utilise déjà `tuple`. Vrai
contrat d'immutabilité.

### D2 — `PlanStep.id` : uniques vs contigus

Les LLM peuvent numéroter `0..n-1` ou `1..n`. **Décision** :
exiger l'unicité, pas la contiguïté. Plus tolérant, zéro
ambiguïté (`depends_on` référence des ids, pas des indices).

### D3 — `AutonomousPlanner` sans `indexer` en paramètre

Le chantier 1 actait `AutonomousPlanner.__init__(llm, indexer,
prompt_manager)`. Or en v1, `plan()` utilise
`build_project_summary_async(str(workspace))` — pas
`ProjectIndexer`. Un paramètre fantôme aurait été de la dette
immédiate. **Décision** : retirer `indexer` du `__init__` en v1.
Sera ajouté en bloc 32 quand l'évaluateur sémantique en aura
besoin.

### D4 — Prompt chargé via `PromptManager.load()` (pas `render()`)

`PromptManager.render()` délègue à `TemplateEngine` dont les
`base_paths` par défaut sont **cwd-relatifs**
(`prompts/react`, `prompts/autonomous`, `prompts/agents`,
`prompts`) et **ignorent** le `base_path` du manager. Résultat :
`render("AUTONOMOUS_PLAN")` ne trouve pas
`prompts/planning/AUTONOMOUS_PLAN.md`.

**Décision** : dans `AutonomousPlanner._build_prompt`,
utiliser `PromptManager.load()` (qui honore `base_path`) puis
substituer les `{{VAR}}` manuellement — exactement ce que fait
`TemplateEngine.render()` en interne, mais avec le bon root.

### D5 — `_target_files` : validation défensive, pas de matching

`ProjectSummary` n'expose **pas** les symboles par fichier, ni la
liste complète des fichiers avec contenu. Il expose
`dependencies_internal: DependencyGraph` (nodes + edges) et
`top_classes`/`top_functions` globaux (cappés à 20).

**Décision** : en v1, `_target_files` fait du **filtrage
défensif** — drop des `files` proposés par le LLM qui ne sont pas
dans `DependencyGraph.nodes ∪ edges`. Pas de matching
symbole→fichier (ce serait de la devinette). Si **toutes** les
étapes se retrouvent sans fichier, downgrade `is_complete=False`.

### D6 — `_known_files_from_summary` : `nodes ∪ edges`, pas `edges` seul

Découvert en cours de route : le `DependencyMapper` ne résout pas
les imports relatifs (`from .core import hello`), donc un projet
dont les modules se connectent en relatif a `edges=()` mais
`nodes` peuplé. `_known_files_from_summary` se basait sur `edges`
seul → early return → aucun filtrage. **Fix** : utiliser
`nodes ∪ edges`. Repéré par
`test_plan_filters_unknown_files` — le test a fait son travail.

---

## Blocages rencontrés

### B1 — `PromptManager.render()` ignore `base_path`

Voir D4. Workaround en place. **Dette notée** : refactor de
`PromptManager` pour passer `base_path` au `TemplateEngine`
initialisé en interne. Hors scope bloc 31 (toucherait tous les
agents existants).

### B2 — `pylint --all-files` échoue hors bloc 31

`pre-commit run --all-files` échoue sur
`src/forgecode/models/selection/scoring/selector.py`,
`src/forgecode/models/core/bootstrap.py`, etc., avec des erreurs
`relative-beyond-top-level` et `no-name-in-module`. **Ces erreurs
sont préexistantes** sur `ci-test`, étrangères au bloc 31.
Contournement : `pre-commit run --files <fichiers du chantier>`.
À traiter dans un commit séparé (nettoyage `models/`).

---

## Dettes notées (hors bloc 31)

1. **`PromptManager.render()` ignore `base_path`** — refactor
   manager → `TemplateEngine` avec le bon root. Voir B1.
2. **`pylint` échoue sur `models/`** — voir B2. À traiter dans
   un commit de nettoyage.
3. **`src/forgecode/models/backends/__init__.py` untracked** —
   présent sur disque, jamais commité. À committer ou ignorer
   séparément.
4. **`_target_files` v1 est défensif, pas sémantique** — le vrai
   ciblage symbole→fichier viendra en bloc 32/33 quand
   `ProjectSummary` exposera les symboles par fichier.

---

## Limites assumées (pas des dettes)

### L1 — `_target_files` v1 : défensif, pas sémantique

`AutonomousPlanner._target_files` filtre les `files` proposés par
le LLM contre `DependencyGraph.nodes ∪ edges`, mais **ne fait pas**
de matching symbole→fichier. Raison : `ProjectSummary` n'expose
pas les symboles par fichier (seulement `top_classes` /
`top_functions` globaux, cappés à 20).

Ce n'est **pas une dette**, c'est une **limite structurelle** de
la v1 qui sera levée en **bloc 32** quand `ProjectSummary` sera
enrichi. Le vrai ciblage nécessite d'exposer
`{fichier → [symboles]}` dans le résumé.

### L2 — `eadb281` reste rouge en CI (commit historique isolé)

`eadb281` (`feat(planning): add Plan, PlanStep and
AutonomousPlanner.plan()`) est antérieur au fix du test
`test_doctor_venv_ok` (`a688f73`). En isolation, ce commit a
toujours l'ancien test qui échoue.

**Ce n'est pas une dette** : c'est un **fait historique**. La
branche en HEAD (`81a2641` → … → futur commit) est verte. La CI
GitHub n'a pas de valeur rétroactive commit-par-commit — seul
l'état de HEAD compte.

Réécrire l'historique (`git rebase`) pour rendre `eadb281` vert
serait **plus risqué** que de le documenter : `origin/ci-test`
est partagé, tout force-push peut casser un clone existant.

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total (chantier 1) | ~1 session |
| LOC ajoutées | 1413 (dont 443 planner, 199 plan, 156 prompt, 515 tests) |
| Tests ajoutés | 26 (12 `test_plan.py`, 14 `test_autonomous_planner.py`) |
| Commits | 1 (`96b10e6`) |
