# ForgeCode — Roadmap

**Version** : 1.1
**Date** : 2026-10-17
**HEAD** : `8d5dce4` (à définir après le commit doc final)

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
| 7–15 | ⏳ à faire | voir vagues ci-dessous |

**Qualité** : Pylint 10/10, Pyright 0, Xenon 0 bloc C, 2838 tests verts.

---

## Les 3 vagues

### 🟢 Vague A — Finalisation du cœur (~40h)

Objectif : terminer ce qui est commencé ou partiellement présent.

| Bloc | Titre | Durée | Priorité | Statut |
|------|-------|-------|----------|--------|
| 6 | Context Engine | 20h | 🔴 haute | ✅ terminé |
| 7 | Memory long-terme (RAG simplifié) | 10h | 🟠 moyenne | ⏳ prochain |
| 8 | Indexer (compréhension projet) | 5h | 🟠 moyenne | ⏳ |
| 9 | Prompt System (unification) | 5h | 🔴 haute | ⏳ |

### 🟡 Vague B — Consolidation produit (~40h)

Objectif : transformer le prototype en produit installable.

| Bloc | Titre | Durée | Priorité |
|------|-------|-------|----------|
| 10 | Sandbox avancée | 10h | 🟠 moyenne |
| 15 | Tests & Quality (E2E + CI) | 15h | 🔴 haute |
| 24 | Packaging & Distribution | 8h | 🔴 haute |
| 30 | Polish / Productization | 15h | 🟠 moyenne |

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
| 13 | Autonomous Runtime | 30h | ⭐⭐ orchestrateur fait déjà |
| 16 | Plugin avancé | 30h | ⭐⭐ après 11 |
| 22 | RAG avancé | 25h | ⭐⭐ bloc 7 suffit |
| 23 | Tool Intelligence | 30h | ⭐ skip |
| 19 | Self-Improving | 40h | ⭐ skip |
| 28 | Collaboration | 40h | ⭐ skip |
| 29 | Analytics | 20h | ⭐ skip |

---

## Blocs hors vague (activation conditionnelle)

| Bloc | Titre | Durée | Condition d'activation |
|------|-------|-------|----------------------|
| 28 | Self-Improve Workflow | 20h | Après vague B, décision explicite |

**Bloc 28 — Self-Improve Workflow** :
Permet à ForgeCode de s'améliorer lui-même sur des tâches spécifiées,
avec review humaine obligatoire. Documenté dans `docs/suivi/bloc_28/`.
**Non activé** tant que la vague B n'est pas terminée.

---

## Décisions actées

- **Ordre de lecture** : chantiers strictement séquentiels, un commit atomique par chantier
- **Rétrocompatibilité** : aucune régression autorisée à chaque commit
- **Qualité** : pre-commit 8/8 obligatoire avant chaque commit (7 hooks + path header)
- **Blocs non prioritaires** : reportés sine die, réévalués si besoin concret
- **Méthode** : copier-coller ciblé tant que le volume reste raisonnable
- **Documentation** : un `docs/suivi/bloc_X/` par bloc, un `chantier_Y.md` par chantier
- **Langue doc** : documentation utilisateur en français ; docstrings Python en anglais (D-DOC-LANG)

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

---

## Prochaine étape

**Bloc 7 — Memory long-terme (RAG simplifié)**.
Voir `docs/suivi/bloc_7/README.md` (à créer).

**Ou** : consolidation du bloc 6 avec tag `v0.8.7-stable` et publication sur PyPI (bloc 24, à évaluer).
