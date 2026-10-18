# Bloc 7 — Journal

Ce fichier trace l'avancement, les décisions prises en cours de route
et les blocages du bloc 7 (Memory long-terme).

**Dépendances** : bloc 6 terminé (`v0.8.7-stable`, 2838 tests).

---

## Chronologie

> **Note** : le commit `81708d6` (chantier 0) a été poussé avant
> l'installation des hooks git. Le `pre-commit run --all-files` a été
> exécuté a posteriori (8/8 Passed). Les commits suivants sont protégés
> par `pre-commit install` (`.git/hooks/pre-commit`).

| # | Chantier | Statut | Commit |
|---|----------|--------|--------|
| 0 | Config mémoire | ✅ terminé | `feat(memory): MemoryConfig (XDG default, no activation flag, fail-fast on relative path)` |
| 1 | Embedder local (`SentenceEmbedder`) | à démarrer | — |
| 2 | Vector store (ChromaDB) | à démarrer | — |
| 3 | MemoryRetriever | à démarrer | — |
| 4 | Intégration MemoryManager + CLI | à démarrer | — |
| 5 | Refactor SBERTRanker → SentenceEmbedder | à démarrer | — |

---

## Décisions prises en cours de route

### Chantier 0 — Config mémoire

- **D-CONFIG-1** : pas de flag `enabled` ni `disabled_by_user` dans
  `MemoryConfig`. L'activation sera déterminée par `MemoryStatus`
  (runtime, chantier 2 ou 3). Un utilisateur qui ne veut pas de
  mémoire désinstalle les deps ; un test injecte `retriever=None`.

- **D-CONFIG-2** : `vector_store_path` par défaut =
  `platformdirs.user_data_dir("forgecode") / "memory"`.
  Pas sous `PROJECT_ROOT` (survit à `rm -rf` / `git clean -fdx`).
  Pas synchronisé (Chroma n'est pas multi-process safe).

- **D-CONFIG-3** : chemins relatifs refusés (`MemoryConfigError`).
  Seuls absolu et `~` acceptés. Fail-fast volontaire — on ne devine
  pas où stocker des données précieuses.

- **D-CONFIG-4** : `platformdirs>=4` ajouté aux dépendances core
  (pas en extra) — nécessaire pour le défaut cross-platform.

### Chantier 1 — Embedder local

(vide)

### Chantier 2 — Vector store (ChromaDB)

(vide)

### Chantier 3 — MemoryRetriever

(vide)

### Chantier 4 — Intégration MemoryManager + CLI

(vide)

### Chantier 5 — Refactor SBERTRanker

(vide)

---

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Durée totale | — |
| Commits | 1 (chantier 0) |
| Tests ajoutés | 19 (chantier 0) |
| LOC src ajoutées | ~250 (`memory/config.py`) |
| LOC tests ajoutées | ~250 (`tests/memory/test_config.py`) |
| Suite complète | 2906 passed (2838 + 68) |

---

## Leçons apprises

(à remplir en fin de bloc)
