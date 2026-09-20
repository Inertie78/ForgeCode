# Analyse de l'arborescence de ForgeCode

Maintenant qu'on a **l'arborescence réelle**, on voit beaucoup mieux le problème architectural.

Globalement, ForgeCode est déjà bien avancé, mais l'arborescence montre une évolution par couches successives : certaines responsabilités sont aujourd'hui réparties entre plusieurs endroits.

**Je ne ferais surtout pas un gros déplacement maintenant**, puisque les **110 tests passent**. Il faut d'abord définir une architecture cible, puis migrer progressivement.

---

# 1. Le problème principal

Je vois actuellement **7 domaines principaux** :

1. `agents/`
2. `cli/`
3. `core/`
4. `models/`
5. `tools/`
6. `memory/`
7. `sandbox/`

À cela s'ajoutent :

- `prompts/`
- `config/`
- `languages/`
- `utils/`
- `plugins/`
- `workspace/`
- `tests/`
- `doc/`

Le problème n'est donc **pas un manque de séparation**.

Au contraire : ForgeCode possède déjà beaucoup de séparation.

Le problème est plutôt que certaines séparations sont **historiques** et ne correspondent plus exactement aux responsabilités actuelles.

---

# 2. `agents/` est devenu trop large

Actuellement :

```text
agents/
├── autonomous/
├── core/
├── orchestrator/
├── react/
└── specialized/
```

C'est probablement le domaine qui mérite le plus d'attention.

On mélange actuellement plusieurs concepts :

```text
agents/
├── types d'agents
├── orchestration
├── exécution
├── boucle autonome
├── boucle ReAct
├── gestion du contexte
├── planification
├── revue
└── infrastructure d'exécution
```

Par exemple :

```text
agents/orchestrator/
├── base.py
├── executor.py
├── planner_flow.py
├── patch_pipeline.py
├── step_dispatcher.py
├── tool_registry.py
├── context_factory.py
├── execution_context.py
├── backup_manager.py
└── startup_validator.py
```

Ce dossier est presque devenu un **mini-framework interne**.

Ce n'est pas nécessairement mauvais.

Mais il faut reconnaître qu'il ne s'agit plus simplement d'un "orchestrator".

---

# 3. `agents/core/` est ambigu

On trouve :

```text
agents/core/
├── architect_agent.py
├── base_agent.py
└── manager.py
```

Le nom `core` est problématique parce qu'il existe déjà :

```text
core/
```

On a donc :

```text
core/
agents/core/
```

Cela oblige à comprendre le contexte pour savoir lequel est concerné.

Et surtout, `agents/core/base_agent.py` contient probablement les abstractions fondamentales des agents.

Ce serait donc plus clair de distinguer :

```text
agents/
└── base/
```

ou éventuellement :

```text
agents/
└── framework/
```

plutôt que :

```text
agents/core/
```

---

# 4. `agents/specialized/` est en revanche une bonne séparation

On a :

```text
agents/specialized/
├── analysis_agent.py
├── coding_agent.py
├── debugger_agent.py
├── planner_agent.py
├── reviewer_agent.py
└── reviewer_strict.py
```

Cette organisation est assez logique.

On comprend immédiatement :

> ce sont les agents spécialisés qui accomplissent des rôles métier.

Je conserverais donc cette idée.

On pourrait même aller vers :

```text
agents/
└── specialized/
    ├── analysis.py
    ├── coding.py
    ├── debugging.py
    ├── planning.py
    └── review.py
```

Mais ce n'est pas prioritaire.

---

# 5. `autonomous/` et `react/` représentent des moteurs d'exécution

Actuellement :

```text
agents/autonomous/
├── autonomous_agent.py
├── iteration_loop.py
├── output_builder.py
└── refactor_detector.py
```

et :

```text
agents/react/
├── parser.py
├── react_loop.py
├── step_executor.py
└── templates.py
```

Architecturalement, ces deux dossiers ressemblent moins à des "agents" qu'à des **modes d'exécution**.

On pourrait donc avoir à terme :

```text
runtime/
├── autonomous/
└── react/
```

ou :

```text
execution/
├── autonomous/
└── react/
```

Cela donnerait une séparation conceptuelle plus propre :

```text
agents/
    = QUI réfléchit

execution/
    = COMMENT l'agent travaille
```

C'est une distinction importante.

---

# 6. `orchestrator/` devrait probablement devenir un domaine à part entière

Le contenu actuel est suffisamment important pour mériter une identité propre.

On a :

```text
agents/orchestrator/
├── agent_factory.py
├── backup_manager.py
├── base.py
├── context_factory.py
├── execution_context.py
├── executor.py
├── handlers/
├── metadata.py
├── patch_pipeline.py
├── planner_flow.py
├── startup_validator.py
├── step_dispatcher.py
└── tool_registry.py
```

On peut déjà identifier plusieurs sous-domaines.

## Orchestration

```text
base.py
agent_factory.py
planner_flow.py
step_dispatcher.py
```

## Exécution

```text
executor.py
execution_context.py
```

## Patch / transaction

```text
patch_pipeline.py
backup_manager.py
```

## Infrastructure outils

```text
tool_registry.py
```

## Validation

```text
startup_validator.py
```

Ce sont des responsabilités différentes.

---

# 7. `tools/` est probablement l'une des parties les mieux structurées

L'organisation actuelle est plutôt bonne :

```text
tools/
├── ast/
├── git/
├── patch/
├── project/
├── shell/
├── system/
└── web/
```

C'est une vraie organisation par domaine fonctionnel.

Par exemple :

```text
tools/ast/
```

contient :

```text
code_mapper.py
diff.py
extract_functions.py
operations.py
reader.py
rename_symbol.py
symbol_finder.py
tool.py
```

Et :

```text
tools/system/
```

contient les opérations de fichiers :

```text
append_file.py
create_directory.py
delete_file.py
edit_file.py
file_exists.py
list_files.py
read_file.py
run_command.py
run_tests.py
search_in_files.py
write_file.py
```

C'est cohérent.

Je **ne déplacerais presque rien dans `tools/` pour l'instant**.

---

# 8. Mais `tools/system/` contient en réalité plusieurs concepts

Par exemple :

```text
read_file
write_file
edit_file
delete_file
```

sont des outils de filesystem.

Mais :

```text
run_command
run_tests
```

sont plutôt des outils d'exécution.

Et :

```text
search_in_files
list_files
file_exists
```

sont des outils de navigation.

Donc une architecture future pourrait devenir :

```text
tools/
├── ast/
├── filesystem/
├── execution/
├── git/
├── patch/
├── project/
├── shell/
└── web/
```

Mais encore une fois :

**pas maintenant.**

La structure actuelle est suffisamment claire pour continuer le développement.

---

# 9. `core/` est actuellement le deuxième gros point architectural

On trouve :

```text
core/
├── config.py
├── constants.py
├── context/
├── events.py
├── exceptions.py
├── logger.py
├── model_router.py
├── prompt_validator.py
├── registry.py
└── startup.py
```

Le problème est que `core` devient progressivement un **fourre-tout**.

On y trouve :

- configuration
- contexte
- événements
- exceptions
- logging
- routing des modèles
- validation des prompts
- registry
- startup

Ce sont des responsabilités très différentes.

Le mot `core` masque donc une architecture interne assez riche.

---

# 10. `core/context/` est plutôt bien identifié

On a :

```text
core/context/
├── context_builder.py
├── context_manager.py
├── file_reader.py
├── file_scanner.py
└── file_scorer.py
```

Cela constitue clairement un sous-système :

> construction et gestion du contexte transmis aux agents/LLM.

Je conserverais cette unité.

---

# 11. `models/` est devenu un véritable sous-système

L'arborescence est :

```text
models/
├── backends/
├── core/
├── fallback/
├── selection/
└── utils/
```

C'est une bonne évolution.

On distingue :

```text
backends/
```

pour les implémentations concrètes :

```text
llama_cpp/
ollama/
```

Puis :

```text
core/
```

pour le framework modèle :

```text
base.py
bootstrap.py
config_loader.py
config_validator.py
hardware.py
model_factory.py
model_loader.py
model_manager.py
model_registry.py
prompts.py
```

Puis :

```text
fallback/
```

et :

```text
selection/
```

C'est une architecture assez saine.

---

# 12. `models/core/` reste cependant trop chargé

On a plusieurs responsabilités :

```text
configuration
+
chargement
+
création
+
registry
+
management
+
hardware
+
prompts
```

Une architecture future pourrait distinguer :

```text
models/
├── backends/
├── config/
├── runtime/
├── registry/
├── routing/
└── fallback/
```

Mais là encore, **ce n'est pas une priorité immédiate**.

Le système fonctionne et les tests couvrent déjà cette zone.

---

# 13. `models/selection/` est une très bonne idée

On trouve :

```text
models/selection/
├── scoring/
├── selection.py
├── task_detector.py
├── task_router.py
└── task_rules.py
```

Cela représente une responsabilité claire :

> déterminer quel modèle utiliser pour quelle tâche.

C'est exactement le genre de séparation qu'on veut conserver.

---

# 14. `cli/` est correctement séparé

L'organisation :

```text
cli/
├── commands/
├── core/
├── runtime/
└── ui/
```

est intéressante.

On a :

```text
commands/
```

pour les commandes.

```text
core/
```

pour l'application CLI.

```text
runtime/
```

pour la boucle d'exécution.

```text
ui/
```

pour l'affichage et l'état UI.

C'est déjà une architecture relativement propre.

---

# 15. `cli/runtime/` et `agents/react/` doivent cependant être distingués

On a :

```text
cli/runtime/
├── chat_loop.py
├── router.py
└── streaming.py
```

et :

```text
agents/react/
├── react_loop.py
├── step_executor.py
└── parser.py
```

Les deux contiennent des "loops".

Mais ce ne sont pas les mêmes choses.

Conceptuellement :

```text
CLI runtime
    ↓
interface utilisateur / session
    ↓
agent execution
    ↓
React / Autonomous
    ↓
orchestrator
```

Il faut donc éviter de fusionner ces couches.

---

# 16. `memory/` est actuellement minimal

```text
memory/
├── manager.py
└── short_term.py
```

C'est cohérent.

Mais il faudra probablement décider plus tard si `memory` appartient :

```text
au runtime
```

ou :

```text
au domaine agent
```

ou :

```text
à l'infrastructure générale
```

Pour l'instant, le garder à la racine est parfaitement acceptable.

---

# 17. `sandbox/` est également bien identifié

```text
sandbox/
└── manager.py
```

Le sandbox est une préoccupation d'infrastructure importante.

Je le garderais séparé.

Il est notamment utilisé par :

```text
tools/
agents/
tests/
```

Donc il ne devrait pas être enfoui dans `tools/`.

---

# 18. `languages/` semble sous-exploité

Actuellement :

```text
languages/
├── registry.py
└── __init__.py
```

Cela indique probablement une future abstraction pour les langages supportés.

C'est pertinent pour ForgeCode puisque le projet fait notamment :

```text
AST
symbol finding
rename
code mapping
diff
```

À terme, `languages/` pourrait devenir important :

```text
languages/
├── registry.py
├── python/
├── javascript/
├── typescript/
├── rust/
└── ...
```

Mais uniquement lorsque le support multi-langage deviendra réel.

---

# 19. `utils/` est encore un peu fourre-tout

On a :

```text
utils/
├── code/
├── files/
├── json/
├── prompts/
└── templates/
```

C'est déjà mieux qu'un seul `utils.py`, mais le principe reste :

> choses utiles à plusieurs domaines.

Le risque est que `utils/` devienne progressivement le nouveau `core/`.

Il faut donc être vigilant.

Par exemple :

```text
utils/templates/engine.py
```

est probablement une infrastructure de prompts/templates.

```text
utils/prompts/loader.py
```

également.

À terme, ces éléments pourraient naturellement vivre dans :

```text
prompts/
```

ou dans un sous-système `infrastructure/prompts`.

---

# 20. `prompts/` est très important et mérite de rester indépendant

La structure :

```text
prompts/
├── autonomous/
├── global/
└── react/
```

est excellente sur le principe.

Les prompts ne sont pas du code Python.

Ils constituent une ressource métier du système.

Il faut donc éviter de les cacher dans :

```text
agents/
```

ou :

```text
utils/
```

Je garderais :

```text
prompts/
```

à la racine.

---

# 21. `config/` doit également rester indépendant

```text
config/
├── models.json
└── settings.json
```

C'est logique.

Le code de configuration est dans :

```text
core/config.py
```

tandis que les données de configuration sont dans :

```text
config/
```

Cette distinction est saine.

---

# 22. `doc/` montre une évolution par étapes

On trouve :

```text
doc/
├── etape_5.md
├── ...
├── etape_30.md
├── general.md
├── ia_prompt.md
├── recap.md
└── terminer/
```

Cela semble être l'historique de construction du projet.

Ce n'est pas nécessairement mauvais.

Mais il faudrait distinguer :

```text
documentation actuelle
```

de :

```text
historique de développement
```

À terme :

```text
docs/
├── architecture/
├── development/
├── guides/
└── history/
```

serait plus clair.

Les `etape_*.md` pourraient alors aller dans :

```text
docs/history/
```

---

# 23. `workspace/` est à surveiller

Actuellement :

```text
workspace/
├── factorial.py
├── hello.py
├── new_file.py
├── test_factorial.py
└── .forgecode_patch.json
```

Il faut distinguer deux choses :

```text
workspace de démonstration / tests
```

et :

```text
workspace utilisateur réel
```

Si `workspace/` est destiné à être le workspace par défaut de ForgeCode, il faudrait éviter d'y conserver des artefacts de test permanents.

Par exemple :

```text
.forgecode_patch.json
```

est un artefact runtime.

Il ne devrait probablement pas être considéré comme un fichier source normal du projet.

---

# 24. Les fichiers à la racine méritent aussi une rationalisation

Actuellement :

```text
check_models.py
clear
main.py
Makefile
pyproject.toml
pytest.ini
README.md
refactor.txt
run_tests.sh
test_bloc5.md
test_forgecode_automated.py
```

Tout n'a pas le même statut.

Les fichiers structurants :

```text
pyproject.toml
README.md
Makefile
```

sont parfaitement normaux.

Mais :

```text
check_models.py
clear
refactor.txt
test_bloc5.md
test_forgecode_automated.py
```

semblent davantage être des outils/scripts de développement ou des artefacts historiques.

Ils pourraient éventuellement être déplacés vers :

```text
scripts/
```

ou :

```text
dev/
```

et les tests vers :

```text
tests/
```

---

# 25. `test_forgecode_automated.py` est particulièrement intéressant

Il est actuellement à la racine :

```text
test_forgecode_automated.py
```

et provoque :

```text
PytestCollectionWarning
```

avec :

```text
TestResult
```

qui n'est pas collectable comme test.

Cela confirme qu'il s'agit probablement d'un ancien harness de test ou d'un script d'automatisation.

Il faudrait idéalement décider :

```text
soit c'est un vrai test
→ tests/

soit c'est un outil
→ scripts/

soit il est obsolète
→ suppression
```

Mais pas forcément maintenant.

---

# 26. L'architecture cible que je recommande

Je viserais progressivement quelque chose de ce genre :

```text
ForgeCode/
│
├── agents/
│   ├── base/
│   ├── specialized/
│   └── ...
│
├── orchestration/
│   ├── orchestrator.py
│   ├── planner.py
│   ├── executor.py
│   ├── dispatcher.py
│   ├── context.py
│   └── metadata.py
│
├── execution/
│   ├── autonomous/
│   └── react/
│
├── tools/
│   ├── ast/
│   ├── filesystem/
│   ├── git/
│   ├── patch/
│   ├── project/
│   ├── shell/
│   ├── execution/
│   └── web/
│
├── models/
│   ├── backends/
│   ├── selection/
│   ├── fallback/
│   └── core/
│
├── core/
│   ├── config/
│   ├── context/
│   ├── events/
│   ├── exceptions/
│   └── startup/
│
├── memory/
├── sandbox/
├── languages/
│
├── cli/
│   ├── commands/
│   ├── runtime/
│   └── ui/
│
├── prompts/
│   ├── autonomous/
│   ├── react/
│   └── global/
│
├── config/
│
├── utils/
│
├── tests/
│
├── docs/
│
├── scripts/
│
├── workspace/
│
├── main.py
├── pyproject.toml
├── Makefile
└── README.md
```

Mais je précise :

**ceci est une architecture cible, pas une proposition de migration immédiate.**

---

# 27. Le point essentiel : ne pas refactorer par déplacement de fichiers

Avec :

```text
110 passed
```

le projet est actuellement dans une excellente position.

Le mauvais réflexe serait :

```text
"l'architecture n'est pas parfaite"
        ↓
déplacer 50 fichiers
        ↓
modifier tous les imports
        ↓
réparer les tests
        ↓
nouveaux bugs
```

Je recommande exactement l'inverse.

---

# 28. La stratégie correcte

Il faut procéder en **4 phases**.

## Phase 1 — Cartographie

Avant de déplacer quoi que ce soit :

```text
module
    ↓
qui l'importe ?
    ↓
qui l'utilise ?
    ↓
qui dépend de lui ?
```

On doit notamment cartographier :

```text
agents
    ↓
orchestrator
    ↓
models
    ↓
tools
    ↓
core
```

et :

```text
CLI
    ↓
orchestrator
    ↓
agents
    ↓
tools
```

---

# 29. Phase 2 — Définir les frontières

Il faut déterminer précisément :

```text
core
```

= infrastructure fondamentale.

```text
agents
```

= capacités cognitives / rôles.

```text
orchestration
```

= coordination des agents.

```text
execution
```

= boucles d'exécution.

```text
tools
```

= capacités d'action.

```text
models
```

= abstraction LLM.

```text
cli
```

= interface utilisateur.

```text
sandbox
```

= isolation/exécution sécurisée.

---

# 30. Phase 3 — Réduire les dépendances croisées

C'est probablement **plus important que l'arborescence elle-même**.

Une architecture avec des dossiers parfaits mais des imports circulaires reste mauvaise.

On veut progressivement quelque chose comme :

```text
CLI
 │
 ▼
Execution
 │
 ▼
Orchestration
 │
 ├──────► Agents
 │
 ├──────► Models
 │
 └──────► Tools
             │
             ▼
          Sandbox
```

Et les composants transversaux :

```text
Core
```

servent d'infrastructure commune.

---

# 31. Ce qu'il faut éviter

Il faut éviter une dépendance de ce genre :

```text
tools
  ↓
agents
  ↓
orchestrator
  ↓
tools
```

ou :

```text
models
  ↓
orchestrator
  ↓
models
```

ou encore :

```text
core
  ↓
agents
  ↓
core
```

Cela crée rapidement des cycles et rend le système difficile à faire évoluer.

---

# 32. Le cas particulier de `ToolRegistry`

Le récent test montre que :

```text
ToolRegistry
```

charge actuellement **31 outils**.

C'est une bonne indication que le registre est devenu un point central.

Il faudrait à terme avoir quelque chose comme :

```text
ToolRegistry
      │
      ├── AST tools
      ├── File tools
      ├── Git tools
      ├── Patch tools
      ├── Project tools
      ├── Shell tools
      ├── Web tools
      └── Execution tools
```

Mais le registry ne devrait idéalement pas connaître toute la logique interne de chaque outil.

Il devrait surtout :

```text
discover
register
resolve
execute
```

---

# 33. Le cas particulier de `AutonomousLoop`

Le bug que nous venons de corriger est justement révélateur.

`AutonomousLoop` dépendait directement de :

```python
self.orch.inject_autonomous_state(ctx)
```

Cela signifie que la boucle autonome connaissait une méthode spécifique de l'implémentation concrète de l'orchestrateur.

Pour un vrai découplage, il serait préférable à terme que `AutonomousLoop` dépende d'une abstraction :

```text
AutonomousExecutionContext
```

ou :

```text
OrchestrationInterface
```

plutôt que d'une méthode concrète.

Le test utilisait :

```python
DummyOrch
```

et le problème est immédiatement apparu.

C'est exactement le type de dépendance que les tests permettent de détecter.

---

# 34. Mais il ne faut pas surcorriger ce point maintenant

La correction actuelle permettant aux 110 tests de passer est suffisante.

On ne doit pas transformer immédiatement :

```python
self.orch.inject_autonomous_state(ctx)
```

en une énorme hiérarchie d'interfaces.

Il faut d'abord stabiliser le comportement.

Puis, lors du prochain refactoring architectural, on pourra extraire les contrats correctement.

---

# 35. Les tests sont maintenant un filet de sécurité

La situation actuelle est très intéressante :

```text
110 passed
```

Cela signifie que nous avons maintenant une **baseline fonctionnelle**.

Avant chaque migration :

```bash
python -m pytest -q --ignore=.old
```

doit rester vert.

Et idéalement après chaque petit déplacement :

```text
tests
    ↓
imports
    ↓
tests
    ↓
imports
    ↓
tests
```

Pas de migration massive.

---

# 36. Priorité des refactorings

Je classerais les sujets ainsi :

### Priorité 1 — Architecture conceptuelle

Définir clairement :

```text
Agent
Orchestrator
Execution
Tool
Model
Context
Sandbox
CLI
```

### Priorité 2 — Dépendances

Cartographier les imports et dépendances entre ces domaines.

### Priorité 3 — `agents/orchestrator`

C'est actuellement le domaine le plus chargé.

### Priorité 4 — `core`

Déterminer ce qui mérite réellement d'être dans `core`.

### Priorité 5 — `utils`

Éviter qu'il devienne un nouveau fourre-tout.

### Priorité 6 — documentation

Transformer progressivement :

```text
doc/etape_*.md
```

en documentation structurée.

### Priorité 7 — nettoyage

Seulement après :

```text
scripts
artefacts
anciens fichiers
images dupliquées
anciens tests
```

---

# 37. Ce que je garderais absolument

Je conserverais pour l'instant :

```text
agents/
cli/
core/
models/
tools/
memory/
sandbox/
languages/
prompts/
config/
tests/
```

Cette organisation de haut niveau est déjà bonne.

Je ne chercherais donc **pas** à transformer immédiatement ForgeCode en une architecture totalement différente.

---

# 38. Les changements que je considère réellement nécessaires

À terme, je vois surtout ces évolutions :

```text
agents/orchestrator/
        ↓
orchestration/
```

et :

```text
agents/autonomous/
agents/react/
        ↓
execution/
```

Puis éventuellement :

```text
agents/core/
        ↓
agents/base/
```

Et progressivement :

```text
tools/system/
        ↓
tools/filesystem/
tools/execution/
```

Enfin :

```text
doc/
        ↓
docs/
```

avec une séparation entre documentation actuelle et historique.

---

# 39. Architecture conceptuelle finale

Le modèle mental que je recommande pour ForgeCode est celui-ci :

```text
                         ┌──────────────┐
                         │     CLI      │
                         └──────┬───────┘
                                │
                                ▼
                     ┌────────────────────┐
                     │     Execution      │
                     │ Autonomous / ReAct │
                     └─────────┬──────────┘
                               │
                               ▼
                     ┌────────────────────┐
                     │   Orchestration    │
                     └───────┬─────┬──────┘
                             │     │
                 ┌───────────┘     └────────────┐
                 ▼                              ▼
          ┌────────────┐                  ┌────────────┐
          │   Agents   │                  │   Models   │
          └──────┬─────┘                  └────────────┘
                 │
                 ▼
          ┌────────────┐
          │    Tools   │
          └──────┬─────┘
                 │
          ┌──────┴──────┐
          ▼             ▼
     ┌─────────┐   ┌──────────┐
     │ Sandbox │   │   Git    │
     └─────────┘   └──────────┘


       ┌─────────────────────────────────┐
       │              Core               │
       │ config / context / events / etc │
       └─────────────────────────────────┘

       ┌──────────────┐    ┌─────────────┐
       │   Prompts    │    │   Memory    │
       └──────────────┘    └─────────────┘
```

---

# Conclusion

**ForgeCode n'a pas besoin d'une réécriture architecturale.**

Il a besoin maintenant d'une **phase de consolidation**.

Les 110 tests verts montrent que le système est suffisamment stable pour commencer cette consolidation intelligemment.

La prochaine étape que je recommande n'est donc **pas de déplacer des fichiers**.

C'est de faire une **cartographie des dépendances réelles** :

```text
module → imports → dépendances → consommateurs
```

À partir de cette cartographie, on pourra déterminer objectivement :

- quels fichiers doivent rester où ils sont ;
- quels fichiers sont mal placés ;
- quels modules sont trop couplés ;
- quelles dépendances sont inversées ;
- quels dossiers doivent être fusionnés ;
- lesquels doivent être séparés ;
- et surtout **dans quel ordre faire les déplacements sans casser les 110 tests**.

C'est cette étape qui permettra de passer d'une arborescence "qui fonctionne" à une architecture ForgeCode réellement propre et durable.
