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

- **D-EMB-1** : lazy loading. Le modèle n'est instancié qu'au premier
  `embed()`. `is_available()` ne charge rien.
- **D-EMB-2** : `model_factory` injectable (L1). Tests sans GPU,
  disque, réseau.
- **D-EMB-3** : `cache_folder=None` par défaut → laisse `HF_HOME`
  décider. Pas de dossier custom inventé pour un modèle tiers.
- **D-EMB-4** : `embed()` retourne `np.ndarray` `(n, dim)` float32.
  Pas de `list[float]`.
- **D-EMB-5** : pas de fallback silencieux. `embed()` lève
  `RuntimeError` explicite si indisponible. La résilience vit dans
  `MemoryManager.remember_long_term()` (chantier 4).
- **D-EMB-6** : un seul `embed(texts)`, pas `encode` +
  `encode_batch`. Une API batch unique, pas de divergence.
- **D-EMB-7** : `local_files_only=True` par défaut (cohérent avec
  `SBERTRanker` du bloc 6).
- **D-EMB-8** : modèle inconnu (`_MODEL_DIMS` absent) → `ValueError`
  à la construction.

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
| Commits | 3 (chantier 0, hygiène, chantier 1) |
| Tests ajoutés | 19 (chantier 0) + 19 (chantier 1) = 38 |
| LOC src ajoutées | ~250 (`memory/config.py`) + ~250 (`core/embedding.py`) |
| LOC tests ajoutées | ~250 (`test_config.py`) + ~230 (`test_embedding.py`) |
| Suite complète | 2925 passed (2838 + 87) |

---

## Leçons apprises

(à remplir en fin de bloc)
