# Bloc 33 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 33.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 1. Gate sémantique (33a) | en cours | docs réécrits, code à venir |
| — | 2. ProceduralMemory (33b) | à démarrer | après 33a |

---

## Décisions prises en cours de route

Toutes les décisions ci-dessous sont motivées par une **lecture du
code réel** (bloc 31/32) ou une **vérification du journal bloc 32**.
Aucune décision n'est inventée.

### D20 — `tests_passed: bool` strict conservé ; `TestResult` reporté

**Motivation** : lecture de `execution_result.py` (bloc 32) révèle
qu'il **n'y a pas de dataclass `TestResult`** aujourd'hui. Le seul
état disponible est `meta_exec.get("test_failed", False)` — un booléen
dans un dict. Introduire `TestResult` maintenant signifierait :

- définir la dataclass ;
- la remplir depuis `meta_exec` qui n'a qu'un booléen → inventer des
  champs vides (`failed_count=0`, `output=""`, etc.) ;
- la sérialiser ;
- la tester ;
- **~150 LOC de dette spéculative pour zéro gain fonctionnel.**

C'est exactement ce que D6 du journal bloc 32 a refusé : « élargir
`tests_passed` à `TestResult | None` sans consommateur = design
spéculatif ».

**Décision** : `tests_passed: bool` strict conservé en 33a. `TestResult`
reporté à un bloc où un consommateur réel réclame plus que `passed`.
L4 du journal bloc 32 est **reformulée** :

> L4 (v2) — `tests_passed: bool` reste suffisant tant que le bridge
> ne consomme que `meta_exec["test_failed"]`. `TestResult` structuré
> sera introduit quand l'orchestrateur aura besoin de `failed_count`,
> `output` tronqué ou `duration` (ex. : rapport d'escalade enrichi).

### D21 — Branchement sur `status == "approved"`

**Motivation** : lecture de `_execute_round`. Le bridge retourne
`"return"` terminal sur `approved` et `review_rejected`. Les autres
états (`rejected`, `fix_required`) retournent déjà `"retry"`.

Brancher `evaluate()` **ailleurs** serait incorrect :

- **Après revise** : non — on n'évalue pas un plan qui va être révisé.
  Gaspillage d'appel LLM sur un plan dont on sait déjà qu'il va changer.
- **Avant escalade `max_revisions_exceeded`** : non — l'escalade
  budget-épuisé doit rester une décision humaine. Mais si `evaluate()`
  dit `satisfied=false` et qu'il reste du budget, on doit `retry`, pas
  escalader.
- **Le bon point est exactement `status == "approved"`** : c'est le
  seul endroit où le bridge s'apprête à déclarer terminé un plan qui
  a passé tests + review. C'est précisément le moment où « tests verts
  ≠ objectif satisfait » doit être vérifié.

**Décision** : branchement dans `_execute_round`, branche `approved`,
avant le `return` terminal.

### D22 — `satisfied=false` → `retry` + budget partagé

**Motivation** : symétrie avec D18 du journal bloc 32
(`tests_passed=false + satisfied=true` → le LLM doit se justifier et
baisser sa confiance). Le pendant opérationnel est :
`tests_passed=true + satisfied=false` → on ne clôt **pas**, on révise.

Le canal `failure` de `_execute_round` est exactement le bon :
`planner.revise(plan, failure, n)` attend une string décrivant ce qui
n'a pas marché. Les `reasons` de `EvaluationResult` sont exactement ça.

**Décision** :
- `failure = "semantic evaluation rejected the plan: " + "; ".join(result.reasons)`
- Budget `_MAX_REVISIONS` **partagé** avec les révisions pour échec
  d'exécution (pas de second compteur — c'est la même boucle).
- Escalade `max_revisions_exceeded` en cas d'épuisement, avec les
  `reasons` de la dernière évaluation dans `detail`.

### D23 — Helper `extract_diff(meta_exec)` dans `execution_result.py`

**Motivation** : `SemanticEvaluator.evaluate()` prend un `diff: str`.
Le bridge n'a **aucun** `diff` aujourd'hui. Il faut l'extraire de
`meta_exec`.

Cohérence D15 du journal bloc 32 : `diff == ""` est un cas valide
(étapes non-édition : analysis, search, read, execute). Le helper doit
donc retourner `""` si absent, pas lever.

**Décision** : `def extract_diff(meta_exec: dict[str, Any]) -> str`
dans `execution_result.py`. Lit `meta_exec.get("diff", "")`. Si la clé
est absente ou la valeur n'est pas une string → `""`. Log debug si
absent (traçabilité).

### D24 — `workspace = Path(orch.config.workspace_root)`

**Motivation** : `evaluate(..., workspace=...)` exécute les exemples
extraits. Le bridge a déjà `workspace = Path(orch.config.workspace_root)`
dans `run_autonomous_iteration`. Réutilisation directe.

**Décision** : `workspace` calculé une fois dans
`run_autonomous_iteration`, passé à `_execute_round`, puis à
`evaluate()`. Pas de recalcul.

### D25 — `SemanticEvaluator` instancié une fois

**Motivation** : `SemanticEvaluator.__init__` instancie un
`PromptManager` (lecture fichier). Instancier à chaque
`_execute_round` serait du gaspillage. Le bridge est déjà dans une
boucle bornée par `_MAX_REVISIONS` (max 3).

**Décision** : `evaluator = SemanticEvaluator(orch.llm)` instancié
**une fois** dans `run_autonomous_iteration`, passé en argument à
`_execute_round`. Le test `test_evaluator_instantiated_once` vérifie
via mock de `__init__`.

### D26 — `LLMError`/`EvaluationError` → escalade

**Motivation** : si `evaluate()` lève `LLMError` (LLM muet) ou
`EvaluationError` (JSON structurellement invalide), on **ne peut pas
décider** si le plan satisfait l'objectif. Réviser sans verdict serait
du bricolage ; continuer comme si tout allait bien serait un mensonge.

**Décision** : `escalate(reason="evaluation_failed", detail=str(exc))`.
Terminal. L'humain tranche.

### D27 — Test e2e vrai LLM marqué `integration`

**Motivation** : L3 du journal bloc 32 demande « test e2e vrai LLM ».
Mais la CI distante n'a pas de LLM. Un test qui skip silencieusement
est un test qui ne teste rien.

**Décision** :
- `@pytest.mark.integration` sur `test_e2e_real_llm_semantic_gate`.
- `pytest.skip("no LLM configured")` si pas de LLM (via fixture
  `llm_available`).
- La CI locale (dev) peut le lancer. La CI distante le skip
  proprement (marqueur filtré).
- Ajout dans `pyproject.toml` (ou `pytest.ini`) : `markers = integration`.

---

## Blocages rencontrés

Aucun à ce stade.

**Contradiction détectée et tranchée** :

- Le résumé de session bloc 32 disait « lever L4 (`TestResult` étendu) ».
  La lecture de `execution_result.py` révèle qu'il **n'y a pas de
  `TestResult`** — seulement un booléen dans un dict. Tranché par D20 :
  `tests_passed: bool` conservé, L4 reformulée.

---

## Limites assumées (mises à jour)

- **L3** — Couvert par D27 (test `integration`).
- **L4 (v2)** — `tests_passed: bool` suffisant tant que le bridge ne
  consomme que `meta_exec["test_failed"]`. `TestResult` reporté (D20).
- **L5-L8** — Inchangées (bloc 32).

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées | — |
| Tests ajoutés | — |
| Commits | 1 (à venir) |
