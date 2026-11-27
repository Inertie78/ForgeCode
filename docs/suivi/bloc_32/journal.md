# Bloc 32 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 32.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 1. SemanticEvaluator | en cours | journal rédigé, code à venir |

---

## Décisions prises en cours de route

Toutes les décisions ci-dessous sont motivées par une **vérification
du code réel** ou une **lecture de prompt réel**. Aucune décision
n'est inventée. La vérification qui a motivé chaque décision est
citée.

### D1 — `examples_run: list[ExampleRun]` (pas `tests_run: list[str]`)

**Motivation** : `tests_run: list[str]` est un mensonge sémantique
si ça contient des exemples, et un `list[str]` est inexploitable
pour l'évaluateur LLM **et** pour l'itération. Le bloc 31 a
séparé `revision_count` de `retry_count` pour la même raison.

**Décision** : dataclass frozen

    @dataclass(frozen=True)
    class ExampleRun:
        example: str
        output: str
        exit_code: int
        duration_ms: int

Cohérent avec `PlanStep` (frozen, tuples).

### D2 — `_run_examples()` réimplémente le pattern de `run_tests/execution.py`

**Motivation** : vérif #8 a révélé **six** implémentations de
subprocess dans le repo. Lecture de `tools/system/run_command.py`
et `tools/system/run_tests/execution.py` :
- `run_command.py` : couplé à `ToolResult`, whitelist/blacklist,
  pas d'API générique réutilisable.
- `run_tests/execution.py` : le bon pattern
  (`asyncio.create_subprocess_exec` + `wait_for` + `terminate`),
  mais couplé à pytest et à la couche outil.

**Décision** : `_run_examples()` réimplémente le pattern dans un
module séparé `example_runner.py`. **Pas** de réutilisation directe
(couplage outil), **pas** de refactoring de `run_tests/execution.py`
(risque de régression production). Même arbitrage que bloc 31 D11
(duplication maîtrisée > refactoring risqué).

`create_subprocess_exec` (pas de shell → métacaractères inoffensifs,
déjà documenté dans `run_command.py`), `wait_for` avec timeout,
`terminate` en cas de timeout.

### D3 — Adversarialité par le prompt, pas par l'instance LLM

**Motivation** : vérifier l'identité d'instance LLM est fragile
(wrapper, lazy, mock). Un même modèle avec deux prompts différents
*est* deux points de vue.

**Décision** : `SemanticEvaluator(llm, prompt_manager)` ne garde pas
l'identité du LLM. L'adversarialité vient du prompt
`SEMANTIC_EVALUATE.md`. Documenté comme choix assumé.

### D4 — `_extract_examples` regex + markdown, pas de LLM

**Motivation** : un second appel LLM pour extraire des exemples =
coût + non-déterminisme + un test de plus à mocker. Regex couvre
90 % des cas d'usage d'un objectif bien rédigé.

**Décision** : extraire :
- les blocs ` ```bash `/` ```sh `/` ```python ` (avec leur langage)
- les lignes préfixées `$ ` ou `> ` en début de ligne
- **pas** les blocs de code non annotés (ambigus : entrée ou sortie ?)

Retourner `list[str]` de commandes prêtes à exécuter. Snippets
Python multi-lignes emballés en `python -c` seulement si
`lang == python`, sinon ignorés en v1.

### D5 — Schéma JSON strict + validation manuelle + `EvaluationError`

**Motivation** : cohérence avec `autonomous_planner.py`
(`_PLAN_SCHEMA` module constant partagé entre prompt et parser,
« one source of truth for field names »).

**Décision** :
- `_EVAL_SCHEMA` module constant dans `evaluation.py`, injecté via
  `{{SCHEMA}}` dans le prompt.
- Validation manuelle (pas pydantic — cohérence avec
  `core/planning/` qui n'utilise pas pydantic).
- `LLMError` pour transport (réponse vide, JSON invalide).
- `EvaluationError` pour structure (champ manquant, type invalide,
  valeur hors bornes). Levée à la 1ère violation, message cite le
  champ fautif et la valeur reçue.

### D6 — `tests_passed: bool` strict ; `TestResult` reporté bloc 33

**Motivation** : vérif #7 a confirmé que `autonomous_bridge.py` ne
consomme pas encore `evaluate()`. Aucun consommateur réel → YAGNI.
Élargir `tests_passed` à `TestResult | None` sans consommateur =
design spéculatif, exactement ce que le bloc 31 a évité
(D3 : « pas d'indexer dans `AutonomousPlanner.__init__` (v1) »).

**Décision** : `tests_passed: bool` strict. Documenté comme
**limite assumée** (L-something) que `TestResult` étendu sera
introduit au bloc 33, quand le bridge branchera `evaluate()` et
qu'un vrai consommateur existera.

### D7 — Scission `example_runner.py` **décidée a priori**

**Motivation** : le pattern subprocess (création, timeout,
terminate, parsing, erreurs) dépasse facilement 100 LOC.
`semantic_evaluator.py` doit rester < 450 LOC.

**Décision** : `example_runner.py` est un fichier séparé dès le
départ, pas une scission a posteriori. Contient
`run_example(example, cwd, timeout) -> ExampleRun` et
`run_examples(examples, cwd, timeout) -> list[ExampleRun]`.

### D8 — `PromptManager(base_path=str(get_prompt_path("planning")))`

**Motivation** : vérif #1-#2 a confirmé que `AutonomousPlanner`
fait exactement ça. Cohérence.

**Décision** : `SemanticEvaluator.__init__` instancie son
`PromptManager` avec `base_path=str(get_prompt_path("planning"))`.

### D9 — Contrainte « 500 LOC » appliquée aux **nouveaux fichiers** du bloc 32

**Motivation** : vérif #9 a révélé que
`autonomous_planner.py` fait **557 LOC**, au-dessus de la
contrainte « fichier > 500 LOC interdit » du README bloc 32.
Contradiction flagrante.

**Décision** : la contrainte s'applique aux **nouveaux fichiers**
du bloc 32. `autonomous_planner.py` (557 LOC) est une dette legacy
documentée, non traitée ici. À scinder en bloc 33 si on y retouche.
Documenté explicitement pour ne pas créer une règle qu'on viole
dès le premier fichier voisin.

### D10 — `EvaluationError` dans `evaluation.py`

**Motivation** : cohérence. `PlanError` est dans `plan.py`, pas
dans `core/exceptions.py`. Suivre le précédent.

**Décision** : `class EvaluationError(ForgeCodeError)` dans
`evaluation.py`.

### D11 — `SEMANTIC_EVALUATE.md` calqué sur `AUTONOMOUS_PLAN.md`

**Motivation** : vérif #10. `AUTONOMOUS_PLAN.md` est excellent :
règle absolue en tête, schéma injecté via `{{SCHEMA}}`, few-shot
(3 cas : simple, multi-step, ambigu → `is_complete: false`),
« HARD CONSTRAINTS — ANY violation = invalid plan », anti-
hallucination.

**Décision** : `SEMANTIC_EVALUATE.md` reprend cette structure :
règle absolue en tête, schéma injecté, few-shot, hard constraints,
anti-hallucination.

### D12 — `SEMANTIC_EVALUATE.md` s'inspire aussi de `reviewer_strict_agent.md`

**Motivation** : vérif #5 + (d) a révélé que le prompt
`react/agents/reviewer/system.md` cité dans le brief **n'existe
pas**. Les vrais prompts reviewer sont dans `autonomous/` :
`reviewer_agent.md` et `reviewer_strict_agent.md`.

`reviewer_strict_agent.md` apporte :
- ton impératif (`MUST`, `NEVER`, `FORBIDDEN`)
- **FORBIDDEN examples** (texte avant JSON, fences markdown,
  JSON multi-lignes) — pédagogiquement supérieur aux seuls cas
  valides
- section « AST RULES » : « ne rejette pas un patch court, juge
  l'intention » → transposé en « ne rejette pas un diff court,
  juge la sémantique par rapport à l'objectif »

**Décision** : `SEMANTIC_EVALUATE.md` combine
`AUTONOMOUS_PLAN.md` (rigueur JSON, few-shot, hard constraints)
et `reviewer_strict_agent.md` (ton impératif, FORBIDDEN examples,
adversarialité).

### D13 — Corriger le commentaire obsolète d'`autonomous_planner.py`

**Motivation** : vérif (c). Le commentaire lignes ~98-100 dit
encore :

    # ``PromptManager.load()`` honors ``base_path``, unlike
    # ``PromptManager.render()`` whose default ``TemplateEngine``
    # uses cwd-relative paths.

Or `manager.py` (post-0457c5b) fait :

    self._engine = TemplateEngine(
        base_paths=[self.base_path, *_DEFAULT_TEMPLATE_PATHS]
    )

Le commentaire **ment** sur le comportement actuel. C'est une
dette documentaire détectée pendant le chantier.

**Décision** : corriger le commentaire dans le commit du chantier 1
(`feat(planning): add EvaluationResult and SemanticEvaluator`).
Correction documentaire triviale, cohérente avec le fix déjà livré.

### D14 — `test_example_runner.py` utilise de vrais subprocess inoffensifs

**Motivation** : mocker `asyncio.create_subprocess_exec` est
fragile et testerait l'implémentation, pas le comportement. Des
commandes inoffensives et rapides (`python -c "print(1)"`,
`false`, `sleep 0.1`) sont déterministes et rapides (< 1s).

**Décision** : `test_example_runner.py` utilise de vrais
subprocess inoffensifs. `test_semantic_evaluator.py` mocke le LLM
(pas le subprocess).

### D15 — `SEMANTIC_EVALUATE.md` gère le cas `diff == ""`

**Motivation** : leçon de `reviewer_agent.md` — les étapes
non-édition (analysis, search, read, execute) n'ont pas de diff.
Notre `evaluate()` reçoit un `diff` — si vide, il faut pouvoir
évaluer quand même.

**Décision** : `SEMANTIC_EVALUATE.md` doit dire explicitement
comment évaluer un diff vide (pertinence de l'output, pas absence
de patch). Hard constraint : si `DIFF` vide ET objectif nécessite
des changements de code → `satisfied: false`.

### D16 — `SEMANTIC_EVALUATE.md` inclut des FORBIDDEN examples

**Motivation** : `reviewer_strict_agent.md` montre les cas
invalides (texte avant, fences, multi-lignes). Pédagogiquement
supérieur aux seuls cas valides.

**Décision** : `SEMANTIC_EVALUATE.md` inclut une section
« FORBIDDEN examples » avec :
- texte avant le JSON
- fences markdown
- JSON multi-lignes

### D17 — `SEMANTIC_EVALUATE.md` a une section « evaluation grammar »

**Motivation** : `AUTONOMOUS_PLAN.md` a une « decomposition
grammar » (3 questions séquentielles avant de produire le JSON).
Absent des reviewers existants. Utile pour forcer une évaluation
structurée.

**Décision** : section « evaluation grammar » avec 3 questions
séquentielles :
1. L'objectif contient-il des exemples explicites ? → vérifier
   `EXAMPLES_RUN`.
2. Le diff contient-il les fichiers/symboles nommés ? → sinon
   `satisfied: false`.
3. Un humain pourrait-il vérifier depuis le diff seul ? → sinon
   `confidence ≤ 0.5`.

### D18 — Garde-fou `TESTS_PASSED: false` + `satisfied: true`

**Motivation** : si les tests échouent mais que le LLM dit
« satisfait », il doit se justifier et baisser sa confiance. Sinon
le LLM peut halluciner un « satisfait » en ignorant les tests
rouges.

**Décision** : hard constraint dans `SEMANTIC_EVALUATE.md` :
si `TESTS_PASSED` est `false` ET `satisfied` est `true` → le LLM
**MUST** expliquer dans `reasons` pourquoi les tests sont faux, et
`confidence ≤ 0.5`. Même garde-fou si `EXAMPLES_RUN` contient un
FAIL et `satisfied` est `true`.

---

## Blocages rencontrés

Aucun blocage. Trois **contradictions** ont été détectées et
tranchées (D9, D12, D13) :

1. **Contrainte 500 LOC vs `autonomous_planner.py` (557 LOC)** —
   tranchée par D9 (contrainte appliquée aux nouveaux fichiers).
2. **Prompt reviewer cité dans le brief**
   (`react/agents/reviewer/system.md`) — **fantôme**. Les vrais
   prompts sont dans `autonomous/`. Tranché par D12.
3. **Commentaire obsolète dans `autonomous_planner.py`** — tranché
   par D13 (correction dans le commit du chantier 1).

---

## Limites assumées (pas dettes)

- **L4** — `tests_passed: bool` strict ; `TestResult` étendu
  reporté au bloc 33, quand le bridge branchera `evaluate()` et
  qu'un vrai consommateur existera (D6).
- **L5** — `_extract_examples` regex + markdown, pas de LLM. Si les
  exemples extraits s'avèrent pauvres en pratique, on ajoutera une
  passe LLM opt-in au bloc 33 (D4).
- **L6** — `_run_examples` réimplémente le pattern de
  `run_tests/execution.py` au lieu de le refactorer. Duplication
  maîtrisée de ~40 lignes (D2).
- **L7** — `autonomous_planner.py` (557 LOC) dépasse la contrainte
  500 LOC. Dette legacy documentée, non traitée dans ce bloc (D9).
- **L8** — Pas de vrai sandbox OS (seccomp, namespaces). Le
  `create_subprocess_exec` sans shell bloque les métacaractères
  triviaux, mais ce n'est pas une sandbox de sécurité complète.
  Niveau attendu pour un outil local. Documenté dans
  `example_runner.py`.

---

## Architecture cible

    src/forgecode/core/planning/
    ├── evaluation.py           # NOUVEAU
    ├── semantic_evaluator.py   # NOUVEAU
    └── example_runner.py       # NOUVEAU

    src/forgecode/prompts/planning/
    └── SEMANTIC_EVALUATE.md    # NOUVEAU

    tests/core/planning/
    ├── test_evaluation.py          # NOUVEAU
    ├── test_example_runner.py      # NOUVEAU
    └── test_semantic_evaluator.py  # NOUVEAU

### Détail par fichier

**`evaluation.py`** (~120 LOC)
- `@dataclass(frozen=True) EvaluationResult` :
  `satisfied: bool`, `reasons: tuple[str, ...]`,
  `confidence: float`, `examples_run: tuple[ExampleRun, ...]`
- `@dataclass(frozen=True) ExampleRun` :
  `example: str`, `output: str`, `exit_code: int`,
  `duration_ms: int`
- `class EvaluationError(ForgeCodeError)`
- `_EVAL_SCHEMA` (module constant, string JSON)
- `evaluation_from_dict(data: dict) -> EvaluationResult`
  (validation manuelle, lève `EvaluationError`)

**`example_runner.py`** (~150 LOC)
- `async def run_example(example: str, cwd: Path, timeout: int) -> ExampleRun`
- `async def run_examples(examples: list[str], cwd: Path, timeout: int) -> list[ExampleRun]`
- Pattern : `asyncio.create_subprocess_exec` + `wait_for` + `terminate`
- Pas de shell, pas de whitelist (la sécurité vient de l'opt-in
  côté appelant, cf. L8)

**`semantic_evaluator.py`** (~250 LOC)
- `class SemanticEvaluator` :
  `__init__(llm: BaseLLM, prompt_manager: PromptManager | None = None)`
  (instancie `PromptManager(base_path=str(get_prompt_path("planning")))`
  si `None`)
- `async def evaluate(objective: str, diff: str, tests_passed: bool, workspace: Path | None = None) -> EvaluationResult`
- `_extract_examples(objective: str) -> list[str]`
- `_build_evaluation_prompt(objective, diff, tests_passed, examples_run) -> str`
- `_parse_llm_response(text: str) -> EvaluationResult`
  (lève `LLMError` si JSON invalide, `EvaluationError` si structure
  invalide)

**`SEMANTIC_EVALUATE.md`** (~150 LOC)
- Règle absolue en tête (JSON only, no fences, single line)
- Rôle adversarial (« find what is missing, not confirm what is present »)
- Inputs : `{{OBJECTIVE}}`, `{{DIFF}}`, `{{TESTS_PASSED}}`,
  `{{EXAMPLES_RUN}}`, `{{PROJECT_SUMMARY}}`
- `{{SCHEMA}}`
- Field rules (4 champs)
- Hard constraints (7, dont D15 et D18)
- Evaluation grammar (3 questions)
- Few-shot : 4 cas valides + 2 FORBIDDEN examples

### Commits cibles

1. `feat(planning): add EvaluationResult and SemanticEvaluator` (chantier 1)
2. `refactor(orchestrator): reduce run_iteration complexity for xenon B` (D19)

Un seul commit atomique (chantier unique).

### Critères de validation

- [ ] `evaluation.py` créé (D1, D5, D10)
- [ ] `example_runner.py` créé (D2, D7, D14)
- [ ] `semantic_evaluator.py` créé (D4, D8)
- [ ] `SEMANTIC_EVALUATE.md` créé (D11, D12, D15, D16, D17, D18)
- [ ] `evaluate()` fonctionne avec LLM mocké
- [ ] Exemples concrets exécutés (D14 : vrais subprocess)
- [ ] Tests passent (6 cas du brief + tests additionnels)
- [ ] Pre-commit 7/7
- [ ] Commentaire obsolète `autonomous_planner.py` corrigé (D13)

---

### D19 — Refactoring `iteration.py` (xenon C → B) séparé du chantier 1

**Motivation** : `xenon --max-absolute B` a détecté `run_iteration`
en **C** (52 lignes, trop de branches). C'était une **dette legacy**
du bloc 31 (le bridge autonome a ajouté des branches au chemin
classique). Le refactoring était nécessaire pour que la CI reste
verte, mais **il ne fait pas partie du chantier 1** (l'évaluateur
sémantique).

**Décision** : refactoring en **commit séparé**
(`refactor(orchestrator): reduce run_iteration complexity for xenon B`),
pour préserver l'atomicité du chantier 1. Documenté ici parce que
le refactoring a été fait **pendant** le bloc 32.

**Changements** :
- `run_iteration` décomposé en 5 helpers privés :
  `_generate_and_validate_plan`, `_prepare_iteration_plan`,
  `_record_analysis_step`, `_execute_iteration`,
  `_resolve_iteration_status`.
- **Garantie D11 préservée** : le bridge autonome est toujours
  en tête de `run_iteration`, et le chemin classique s'exécute
  « comme avant le refactoring » (commentaire explicite dans
  `run_iteration`).
- **Commentaire « multi-turn fix » restauré** dans
  `_prepare_iteration_plan` (il documente pourquoi
  `inject_reads_before_edits` existe).
- **Annotation `_execute_iteration -> tuple[str, Any]`** (au lieu
  de `tuple[Any, Any]`) + docstring précisée.
- **`assert plan is not None` / `assert prepared_plan is not None`**
  documentent les post-conditions des helpers et aident
  pyright/mypy.

**Tests** : 3292 passed (aucun test modifié — le refactoring est
neutre comportementalement).

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées | — |
| Tests ajoutés | — |
| Commits | 1 (à venir) |
