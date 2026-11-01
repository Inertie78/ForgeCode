# Bloc 9 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 9.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-01 | 1. PromptManager | ✅ terminé | commit `f779f5c` — 4 fichiers, 320 insertions |
| 2026-11-01 | 2. Injection runtime | ✅ terminé | commit `b3a6dc7` — 2 fichiers, 253 insertions |
| 2026-11-01 | 3. Doc + dépréciation | ✅ terminé | commit `e41088c` — 6 fichiers |

---

## Décisions prises en cours de route

| Date | Chantier | Décision | Raison |
|------|----------|----------|--------|
| 2026-11-01 | 1 | Injection optionnelle `loader` / `template_engine` / `validator` dans `__init__` | Testabilité sans monkey-patching ; évite les patchs de modules |
| 2026-11-01 | 1 | `_validator_root_from` dérive la racine `prompts/` depuis `base_path` (`autonomous` → parent) | `PromptValidator` attend la racine, pas le sous-dossier |
| 2026-11-01 | 1 | Renommage `**vars` → `**variables` dans `PromptManager` | Pyright/Pylint : `W0622` (`redefined-builtin`) bloquait le commit |
| 2026-11-01 | 2 | `compose(name, ctx, *, tools=None, memory=None)` (option A) | Séparation contexte (entrée) / tools+memory (capacités) ; évite pollution d'`AgentContext` |
| 2026-11-01 | 2 | `context` = `metadata["files"] > workspace_root > ""` | Fichiers in-scope prioritaires ; fallback workspace ; `""` sinon (jamais `None`) |
| 2026-11-01 | 2 | Import `AgentContext` via `TYPE_CHECKING` | Utils ne dépend pas d'agents au runtime ; 0 cycle possible |
| 2026-11-01 | 2 | Log DEBUG structuré `compose` (D4) | Diagnostiquer les variables vides en prod sans logger les contenus |
| 2026-11-01 | 2 | Test intégration sur vrai `AgentContext` (D6) | Attrape les régressions de signature même quand `_ctx(**overrides)` reste vert |
| 2026-11-01 | 2 | Helper de test `_ctx(**overrides: Any)` + `base: dict[str, Any]` | Pyright strict refusait l'union inférée `str \| list \| dict` |

---

## Blocages rencontrés

| Date | Chantier | Blocage | Résolution |
|------|----------|---------|------------|
| 2026-11-01 | 1 | Pylint `W0622: Redefining built-in 'vars'` sur `render` et `agent` | Renommage `**vars` → `**variables` dans `PromptManager` (pas dans `TemplateEngine`, hors-scope) |
| 2026-11-01 | 2 | Pyright : `AgentContext(**base)` refuse l'union `str \| list \| dict` | Typage explicite `overrides: Any` + `base: dict[str, Any]` dans le helper de test |
| 2026-11-01 | 2 | Hook `trailing-whitespace` a échoué au 1er passage puis auto-corrigé | Relance `pre-commit run --all-files` — comportement standard des hooks `fixing` |

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | ~5h (3 chantiers) |
| LOC ajoutées | manager.py ~215, test_manager.py ~140, test_composition.py ~150, docs/PROMPTS.md ~250 |
| Tests ajoutés | 30 (13 + 17) |
| Commits | 3 (`f779f5c`, `b3a6dc7`, `e41088c`) |
