# Bloc 7 — Journal

Ce fichier trace l'avancement, les décisions prises en cours de route
et les blocages du bloc 7 (Memory long-terme).

**Dépendances** : bloc 6 terminé (`v0.8.7-stable`, 2838 tests).

---

## Chronologie

| # | Chantier | Statut | Commit |
|---|----------|--------|--------|
| 0 | Config mémoire | ✅ terminé | `feat(memory): MemoryConfig (XDG default, no activation flag, fail-fast on relative path)` |
| — | Hygiène pre-commit (71 fichiers tests) | ✅ terminé | `chore(tests): pre-commit auto-fixes (pylint unused imports/vars, end of files)` |
| 1 | Embedder local (`SentenceEmbedder`) | ✅ terminé | `feat(core): SentenceEmbedder (lazy, injectable factory)` |
| — | GGUF configs + bench.mk | ✅ terminé | `chore(bench): add GGUF configs deepseek14b + llama31` |
| 2 | Vector store (ChromaDB) | ✅ terminé | `feat(memory): VectorStore (ChromaDB, persistent, injectable client)` |
| 3 | MemoryRetriever | ✅ terminé | `feat(memory): MemoryRetriever (top-k, strict, id generating)` |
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

- **D-VS-1** : `VectorStore` réutilise `MemoryConfig`. Pas de
  `VectorStoreConfig` séparée. Une source de vérité pour `path`,
  `collection`.
- **D-VS-2** : `client_factory` injectable (L1). Les tests unitaires
  utilisent un fake client dict en mémoire. 1 test d'intégration
  marqué `@pytest.mark.integration`, désélectionné par défaut via
  `addopts = "-m 'not integration'"`.
- **D-VS-3** : `SearchHit.distance` (ce que Chroma retourne) +
  `property similarity = 1 - distance`. Pas de `score` ambigu.
- **D-VS-4** : `vector: np.ndarray` partout, pas `list[float]`.
- **D-VS-5** : `get(id)` inclus (le CLI `forge memory search` en a
  besoin).
- **D-VS-6** : `is_available()` via `find_spec("chromadb")`, lazy
  (ne charge rien). Retourne `True` si une factory est injectée
  (responsabilité de l'appelant).
- **D-VS-7** : `RuntimeError` explicite si Chroma absent. Vérifié
  **uniquement** quand la factory par défaut est utilisée. La
  résilience vit dans `MemoryManager` (chantier 4).
- **D-VS-8** : extra `[vector]` séparé de `[semantic]`
  (`chromadb` ≠ `sentence-transformers`).
- **D-VS-9** : `clear()` supprime et recrée la collection (pas de
  `delete(where={})` fragile).

### Chantier 3 — MemoryRetriever

- **D-RET-1** : `MemoryRetriever(embedder, store)` — injection stricte
  des deux deps. Pas de construction interne.
- **D-RET-2** : `remember(text, metadata) -> str` : l'id est généré
  (`uuid4().hex`). L'appelant n'invente pas d'id.
- **D-RET-3** : `remember_with_id(id, text, metadata)` pour les cas
  où l'appelant a un id (import, migration).
- **D-RET-4** : `is_available()` = `embedder.is_available() and
  store.is_available()`. Pas de flag caché.
- **D-RET-5** : **strict** (L4). `search()` lève `RuntimeError` si
  indisponible. La résilience vit dans `MemoryManager` (chantier 4).
- **D-RET-6** : `search()` sur corpus vide → `[]` (cas légitime, pas
  d'erreur).
- **D-RET-7** : le retriever ne gère pas la config : il reçoit
  `top_k` par appel. `MemoryConfig.top_k` est le défaut côté
  `MemoryManager`.

### Chantier 4 — Intégration MemoryManager + CLI

(vide)

### Chantier 5 — Refactor SBERTRanker

(vide)

---

## Blocages rencontrés

### Chantier 2 — VectorStore (résolu)

- **`pre-commit` boucle sur 3 fichiers tests** (newlines manquants).
  Résolu par : `git stash -u` du chantier 1, `pre-commit run --all-files`
  jusqu'à stabilité, puis commit hygiène séparé (`bee0b8e`).
- **Bug de conception dans `VectorStore`** : `_ensure_available()`
  appelé en début de chaque méthode bloquait les tests utilisant un
  fake client (le check Chroma court-circuitait l'injection).
  Résolu par : check déplacé dans `_ensure_client()`, conditionné à
  `_uses_default_factory`.
- **Pyright** : `vector_store_path="/tmp/fake"` (str) au lieu de
  `Path("/tmp/fake")` dans les tests. Corrigé.
- **Pylint** : `id` (redefined-builtin) + `import chromadb`
  (import-error). Corrigé par `# pylint: disable` ciblés.

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Durée totale | ~4h (chantiers 0, 1, hygiène, bench, 2) |
| Commits | 6 (`81708d6`, `6835efc`, `bee0b8e`, `b68c170`, `9f42571`, chantier 2) |
| Tests ajoutés | 19 (chantier 0) + 19 (chantier 1) + 19 (chantier 2) = 57 |
| LOC src ajoutées | ~250 (`config.py`) + ~250 (`embedding.py`) + ~380 (`vector_store.py`) = ~880 |
| LOC tests ajoutées | ~250 (`test_config.py`) + ~230 (`test_embedding.py`) + ~330 (`test_vector_store.py`) = ~810 |
- Chantier 3 : +~230 LOC src (`retrieval.py`), +~254 LOC tests (`test_retrieval.py`), 10 tests.

---

## Leçons apprises

(à remplir en fin de bloc)
