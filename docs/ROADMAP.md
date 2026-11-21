# ForgeCode — Roadmap

**Version** : 1.5
**Date** : 2026-11-21
**HEAD** : `2fe1318`

---

## Vision

ForgeCode est un clone open source de Claude Code, en Python 3.12+,
async-first, fortement typé.

Objectif : un agent développeur autonome, local, extensible, prêt
pour un usage quotidien sur des projets Python réels.

---

## État actuel

| Bloc | Statut | Notes |
|------|--------|-------|
| 1. Core Foundation | ✅ | config, constants, logger, exceptions, registry, events |
| 2. CLI Terminal | ✅ | chat, streaming, slash commands, panels Rich |
| 3. LLM Layer | ✅ | Ollama, llama_cpp, LazyLLM, metrics, fallback |
| 4. Agent Engine | ✅ | ReAct, Planner, Coding, Reviewer, Debugger, Architect, Orchestrator |
| 5. Tool System | ✅ | filesystem, shell, git, AST, project, web, patch, quality gate |
| 6. Context Engine | ✅ | ranking multi-stratégies + summarizer hybride |
| 7–9 | ✅ | voir vagues ci-dessous (Vague A terminée) |
| 10–34 | ⏳ à faire | voir vagues ci-dessous (blocs 10, 15 ✅) |

**Qualité** : Pylint 10/10, Pyright 0, Xenon 0 bloc C, 3213 tests verts.
**Bug 1 (reviewer verdict)** : ✅ résolu au chantier 5 du bloc 15.

---

## Les 4 vagues

> **Note** : la Vague D (autonomie de haut niveau) est la **finalité
> du projet**. Elle vient après la Vague B (consolidation produit)
> car elle a besoin d'une base stable pour être testée de façon fiable.
> Ordre d'exécution : **A → B → D → C**.

### 🟢 Vague A — Finalisation du cœur (~40h)

Objectif : terminer ce qui est commencé ou partiellement présent.

| Bloc | Titre | Durée | Priorité | Statut |
|------|-------|-------|----------|--------|
| 6 | Context Engine | 20h | 🔴 haute | ✅ terminé |
| 7 | Memory long-terme (RAG simplifié) | 10h | 🟠 moyenne | ✅ terminé |
| 8 | Indexer (compréhension projet) | 5h | 🟠 moyenne | ✅ terminé |
| 9 | Prompt System (unification) | 5h | 🔴 haute | ✅ terminé |

### 🟡 Vague B — Consolidation produit (~40h)

Objectif : transformer le prototype en produit installable.

| Bloc | Titre | Durée | Priorité | Statut |
|------|-------|-------|----------|--------|
| 10 | Sandbox avancée | 10h | 🟠 moyenne | ✅ terminé |
| 15 | Tests & Quality (E2E + CI) | 15h | 🔴 haute | ✅ terminé |
| 24 | Packaging & Distribution | 8h | 🔴 haute | ✅ terminé |
| 30 | Polish / Productization | 15h | 🟠 moyenne | ✅ terminé |

### 🔵 Vague C — Extensions optionnelles (au choix)

Objectif : piocher selon les besoins réels. Ordre = ratio valeur/effort.

| Bloc | Titre | Durée | Verdict |
|------|-------|-------|---------|
| 27 | Error Recovery | 15h | ⭐⭐⭐⭐ fort |
| 11 | Plugin System | 20h | ⭐⭐⭐ moyen |
| 14 | TUI avancée | 30h | ⭐⭐⭐ moyen |
| 17 | Performance & Scaling | 20h | ⭐⭐⭐ moyen |
| 18 | Deployment | 15h | ⭐⭐ selon besoin |
| 20 | Final Integration | 20h | ⭐⭐⭐ à faire à la fin |
| 21 | DX & CLI UX | 25h | ⭐⭐⭐ après 30 |
| 25 | Config avancée | 15h | ⭐⭐ plus tard |
| 26 | Workflows DSL | 25h | ⭐⭐ YAGNI |
| 12 | Telemetry | 15h | ⭐⭐ logs suffisent |
| 13 | Autonomous Runtime | 30h | ⭐⭐ **absorbé par Vague D** — ne pas planifier séparément |
| 16 | Plugin avancé | 30h | ⭐⭐ après 11 |
| 22 | RAG avancé | 25h | ⭐⭐ bloc 7 suffit |
| 23 | Tool Intelligence | 30h | ⭐ skip |
| 19 | Self-Improving | 40h | ⭐ skip |
| 28 | Collaboration | 40h | ⭐ skip |
| 29 | Analytics | 20h | ⭐ skip |

### 🟣 Vague D — Autonomie de haut niveau (~80h)

Objectif : passer d'un agent « qui exécute un plan fourni » à un agent
« qui décide, évalue et itère ». **Prérequis** : vague A terminée,
orchestrateur actuel stable. Cette vague **absorbe** le bloc 13
(Autonomous Runtime) et **conditionne** le bloc 28 (Self-Improve).

| Bloc | Titre | Durée | Priorité | Dépend de |
|------|-------|-------|----------|-----------|
| 31 | Planificateur autonome | 20h | 🔴 haute | bloc 9 (Prompt System) |
| 32 | Évaluateur sémantique | 20h | 🔴 haute | bloc 31 |
| 33 | Mémoire procédurale | 15h | 🟠 moyenne | bloc 7 (RAG factuel) + 31 |
| 34 | Boucle agent complète | 25h | 🔴 haute | blocs 31, 32, 33 |

### Détail Vague D

#### Bloc 31 — Planificateur autonome

**Objectif** : décomposer un objectif de haut niveau (« ajoute une
commande `forge export` ») en tâches atomiques exécutables par
l'orchestrateur actuel.

**Existant réutilisé** :
- `agents/orchestrator/` : boucle plan → execute → verify
- `agents/planner/` (bloc 4) : génération de plans à partir de specs
- `core/indexer/` (bloc 8) : compréhension structurelle pour cibler les fichiers

**Nouveau** :
- Décomposition **itérative** : le plan initial est révisé après chaque échec
- **Ciblage** par l'indexer : le plan indique des fichiers/symboles précis
- **Arrêt explicite** : le planificateur doit savoir dire « je ne sais pas »
  (et demander de l'aide humaine plutôt qu'inventer)

**Livrable** : `core/planning/autonomous_planner.py` + tests.

#### Bloc 32 — Évaluateur sémantique

**Objectif** : au-delà des tests unitaires (« ça compile et passe »),
vérifier que le code fait **ce qui était demandé**.

**Existant réutilisé** :
- `agents/reviewer/` (bloc 4) : revue de code LLM
- `agents/debugger/` (bloc 4) : diagnostic d'erreurs

**Nouveau** :
- **Second LLM critique** : un prompt différent (adversarial) évalue
  le diff par rapport à la demande initiale
- **Exécution d'exemples** : si la demande contient des cas concrets
  (« `forge export --format html` doit produire X »), les exécuter
- **Rapport structuré** : `{satisfied: bool, reasons: [...], tests_run: [...]}`
  pour que le planificateur puisse itérer

**Livrable** : `core/planning/semantic_evaluator.py` + prompt dédié + tests.

#### Bloc 33 — Mémoire procédurale

**Objectif** : mémoriser les **plans** qui ont réussi (pas les faits —
ça c'est le bloc 7). Réutiliser un plan pour une tâche similaire.

**Existant réutilisé** :
- Bloc 7 (ChromaDB) : stockage vectoriel
- Bloc 8 (indexer) : description structurelle du projet au moment du plan

**Nouveau** :
- **Schéma** : `PlanRecord {objective, plan, files_touched, outcome, project_fingerprint}`
- **Recherche par similarité** : avant de planifier, chercher un plan
  analogue réussi → proposer comme point de départ
- **Feedback loop** : les échecs sont aussi mémorisés (anti-patterns)

**Livrable** : `core/memory/procedural.py` + tests.

**Différence avec bloc 7** : bloc 7 stocke des **faits** (docs, code lu),
bloc 33 stocke des **procédures** (comment faire X). Vocabulaires distincts.

#### Bloc 34 — Boucle agent complète

**Objectif** : `while not satisfied: plan → act → evaluate`.

**Existant réutilisé** :
- Orchestrateur actuel (plan fourni → exécution)
- Bloc 31 (planificateur), 32 (évaluateur), 33 (mémoire)

**Nouveau** :
- **Boucle de haut niveau** : `objective → [plan → execute → evaluate] × N`
- **Budget** : limite de temps / tokens / itérations (sinon boucle infinie)
- **Escalade** : après K échecs, redemander à l'humain (point de contrôle)
- **Trace** : chaque itération produit un log structuré pour audit

**Livrable** : `core/agent/autonomous_loop.py` + tests E2E.

**Blocage volontaire** : **pas de self-modification** (le code de ForgeCode
lui-même n'est pas modifié) tant que le bloc 28 n'est pas activé explicitement.

---

## Blocs hors vague (activation conditionnelle)

| Bloc | Titre | Durée | Condition d'activation |
|------|-------|-------|----------------------|
| 28 | Self-Improve Workflow | 20h | Après **vague D** complète, décision explicite |

**Bloc 28 — Self-Improve Workflow** :
Permet à ForgeCode de s'améliorer lui-même sur des tâches spécifiées,
avec review humaine obligatoire. Documenté dans `docs/suivi/bloc_28/`.
**Non activé** tant que la vague D (autonomie) n'est pas terminée —
le workflow d'auto-amélioration suppose que l'évaluateur sémantique
(bloc 32) existe et fonctionne.

---

## Décisions actées

- **Ordre de lecture** : chantiers strictement séquentiels, un commit atomique par chantier
- **Rétrocompatibilité** : aucune régression autorisée à chaque commit
- **Qualité** : pre-commit 8/8 obligatoire avant chaque commit (7 hooks + path header)
- **Blocs non prioritaires** : reportés sine die, réévalués si besoin concret
- **Méthode** : copier-coller ciblé tant que le volume reste raisonnable
- **Documentation** : un `docs/suivi/bloc_X/` par bloc, un `chantier_Y.md` par chantier
- **Langue doc** : documentation utilisateur en français ; docstrings Python en anglais (D-DOC-LANG)
- **Ordre des vagues** : A → B → D → C. La Vague D (autonomie) vient
  **après** la consolidation produit (B), car elle dépend d'une base
  stable pour être testée de façon fiable.
- **Finalité du projet** : la Vague D (blocs 31-34) est l'objectif final.
  Les vagues A, B, C sont des étapes vers elle. Bloc 13 absorbé.

---

## Journal des décisions majeures

| Date | Décision | Raison |
|------|----------|--------|
| 2026-10-14 | Resserrement à ~15 blocs sur 3 vagues | 30 blocs = 250h+ irréaliste |
| 2026-10-14 | Ordre A pour bloc 6 (summarizer d'abord) | Résout un fichier vide depuis longtemps |
| 2026-10-14 | Blocs 12, 13, 19, 22, 23, 28, 29 en skip | Ratio valeur/effort défavorable |
| 2026-10-14 | Bloc 7 = ChromaDB (pas FAISS) | Persistance native |
| 2026-10-14 | Bloc 8 = `ast` stdlib (pas tree-sitter) | Pas de dépendance C, cohérent avec l'existant |
| 2026-10-15 | Hook `check-path-header` ajouté au pre-commit | Convention projet rendue automatique |
| 2026-10-16 | `tree-sitter` pinné `<0.22` (fix compatibilité) | `tree-sitter-languages` archivé depuis 2022 |
| 2026-10-17 | Bloc 6 terminé (8 chantiers) | Context Engine complet |
| 2026-11-01 | Vague D ajoutée (blocs 31-34) | L'autonomie de haut niveau est la finalité. Chemin explicite : planificateur → évaluateur → mémoire procédurale → boucle |
| 2026-11-01 | Bloc 13 (Autonomous Runtime) marqué absorbé | Ne pas dupliquer planificateur/évaluateur/boucle |
| 2026-11-01 | Bloc 28 conditionné à la Vague D | L'auto-amélioration suppose l'évaluateur sémantique (bloc 32) |
| 2026-11-01 | Bloc 9 terminé (3 chantiers) | Prompt System unifié : `PromptManager` + injection runtime + doc `docs/PROMPTS.md` |
| 2026-11-08 | Bloc 15 terminé (4 chantiers) | CI GitHub Actions verte, Makefile, TESTING.md, 3212 tests |
| 2026-11-16 | Bug 1 (reviewer verdict) corrigé | `handle_review_step` reçoit le vrai `exec_ctx`, `review_rejected` stoppe le flow, rollback effectif. 3213 tests verts |
| 2026-11-21 | Bloc 24 terminé (3 chantiers) | Packaging hatchling, version 0.8.6, LICENSE MIT, CHANGELOG, wheel + sdist, INSTALL.md |
| 2026-11-21 | Bloc 30 terminé (4 chantiers) | Vague B complète. `forgecode init`, `forgecode doctor`, 3 exemples, docs utilisateur. |

---

## Prochaine étape

**Vague B — Consolidation produit** (blocs 10, 15, 24, 30).

La Vague A est terminée (blocs 6, 7, 8, 9 ✅).
Bloc 10 (Sandbox) ✅ et bloc 15 (Tests & Quality) ✅ sont terminés.

**Prochaine étape** : Vague D (autonomie de haut niveau).

La Vague B est **complète** (blocs 10, 15, 24, 30 ✅) le 2026-11-21 :
- Bloc 24 : packaging hatchling, wheel + sdist, INSTALL.md
- Bloc 30 : wizard `forgecode init`, diagnostic `forgecode doctor`,
  3 exemples, QUICKSTART, USER_GUIDE, FAQ

**Prochain bloc** : bloc 31 (Planificateur autonome), début de la Vague D.

**Après** : Vague D (autonomie) puis Vague C (extensions optionnelles).

La Vague D est la finalité : elle transforme ForgeCode d'un « agent qui
exécute un plan fourni » en un « agent qui décide, évalue et itère ».
