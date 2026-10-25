# Bloc 7 — Journal

Ce fichier trace l'avancement, les décisions prises en cours de route
et les blocages du bloc 7 (Memory long-terme).

**Dépendances** : bloc 6 terminé (`v0.8.7-stable`, 2838 tests).
**Statut** : ✅ terminé (7 commits, 6 chantiers + hygiène + bench).

---

## Chronologie

| # | Chantier | Statut | Commit |
|---|----------|--------|--------|
| 0 | Config mémoire | ✅ terminé | `81708d6` |
| — | Hygiène pre-commit (71 fichiers tests) | ✅ terminé | `bee0b8e` |
| 1 | Embedder local (`SentenceEmbedder`) | ✅ terminé | `b68c170` |
| — | GGUF configs + bench.mk | ✅ terminé | `9f42571` |
| 2 | Vector store (ChromaDB) | ✅ terminé | `52cf638` |
| 3 | MemoryRetriever | ✅ terminé | `1fe02d2` |
| 4 | Intégration MemoryManager + CLI | ✅ terminé | `2235ced` (+ `650b3a1` list_ids, `997fb81` manager) |
| 5 | Refactor SBERTRanker → SentenceEmbedder | ✅ terminé | `aaad424` |
| — | Doc utilisateur `docs/MEMORY.md` | ✅ terminé | `e3512c3` |

HEAD final : `e3512c3` (à jour avec `origin/master`).

---

## Décisions prises en cours de route

### Chantier 0 — Config mémoire

- **D-CONFIG-1** : pas de flag `enabled` ni `disabled_by_user` dans
  `MemoryConfig`. L'activation est déterminée par la présence des
  deps (extra `[semantic]` / `[vector]`) et par `is_available()`.
  Un utilisateur qui ne veut pas de mémoire désinstalle les deps ;
  un test injecte `retriever=None`.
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
- **D-VS-10** : `list_ids()` ajouté (bloc 7, chantier 4) pour
  `forge memory stats/prune`. Ne charge pas les vecteurs.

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
- **D-RET-8** : Protocols `EmbedderProtocol` et `VectorStoreProtocol`
  (L1). `MemoryRetriever.__init__` type contre les Protocols, pas
  contre les classes concrètes. Les fakes des tests n'héritent pas
  des classes concrètes.

### Chantier 4 — Intégration MemoryManager + CLI

- **D-MGR-1** : `MemoryManager()` sans argument = comportement
  bloc 4 (court-terme seul). Zéro régression.
- **D-MGR-2** : `MemoryManager(config=MemoryConfig())` tente de
  construire le long-terme. Si les deps manquent → `long_term = None`
  + WARNING unique.
- **D-MGR-3** : `retriever` injectable (L1). Tests avec fake.
- **D-MGR-4** : `remember_long_term(text, metadata) -> str | None`.
  `None` = long-terme indisponible, **jamais** de faux id.
- **D-MGR-5** : `long_term` est une **property** (pas d'attribut
  mutable). On ne remplace pas le retriever après construction.
- **D-MGR-6** : `MemoryConfig` reste dans `memory/config.py` (L5).
  **Pas** dans `core/config.py`. `Settings` Pydantic ne la connaît
  pas.
- **D-MGR-7** : CLI `forge memory` : sous-commandes `stats`,
  `search`, `prune`, `clear`, `download-model`.
- **D-MGR-8** : `prune` explicite (`--keep-last N` ou
  `--older-than D`), pas de purge automatique. `clear` demande
  `--yes`.
- **D-MGR-9** : `__init__.py` exporte explicitement via `__all__` :
  `MemoryManager`, `MemoryConfig`, `MemoryConfigError`,
  `ShortTermMemory`, `SentenceEmbedder`, `VectorStore`,
  `MemoryRetriever`, `SearchHit`, `is_chromadb_installed`.

### Chantier 5 — Refactor SBERTRanker

- **D-REF-1** : `SBERTRanker` peut instancier un `SentenceEmbedder`
  en interne (chemin par défaut) **ou** recevoir un `embedder`
  injecté (nouveau, L1) **ou** recevoir un `model_factory` legacy
  (bloc 6, conservé).
- **D-REF-2** : API publique de `SBERTRanker` **inchangée** :
  `model_name`, `cache_folder`, `local_files_only`,
  `model_factory` restent des paramètres de constructeur.
- **D-REF-3** : `_cached_default_model_factory` local **conservé**
  (marqué déprécié). Sera supprimé au bloc 8, quand les tests
  `TestModelCaching` seront adaptés.
- **D-REF-4** : **aucun test modifié** dans
  `tests/core/test_context_ranking_sbert.py`. Contrainte dure,
  respectée.
- **D-REF-5** : le scoring (cosinus sur summaries) reste dans
  `SBERTRanker`. `SentenceEmbedder` ne fait qu'encoder.

---

## Écarts assumés au plan initial

Le bloc 7 a rencontré des incompatibilités entre décisions initiales
et contraintes réelles. Les écarts suivants sont **documentés et
assumés** :

### Chantier 3 — `VectorStore.list_ids()` ajouté

Le plan ne prévoyait pas `list_ids`. Le CLI `forge memory prune`
en a besoin (sans, impossible de savoir *quels* ids supprimer).
Ajouté en cours de route (commit `650b3a1`), 2 tests, ~15 LOC.

### Chantier 4 — `prune --keep-last` dépend de `created_at`

`uuid4().hex` n'est **pas** chronologique. `prune --keep-last N`
trie par `metadata["created_at"]` si présent, sinon par id
(fallback arbitraire documenté). **Solution à venir** : injecter
`created_at` automatiquement dans `MemoryRetriever.remember()`
(bloc 8).

### Chantier 5 — Chemin legacy `SBERTRanker` conservé

**Le plan initial était irréaliste.** `SentenceEmbedder` (chantier 1)
a des contrats plus stricts que `SBERTRanker` (bloc 6) :

1. **Validation de dimension** (D-EMB-4/8) : `SentenceEmbedder.embed()`
   vérifie que `array.shape[1] == _MODEL_DIMS[model_name]`. Les fakes
   des tests bloc 6 (`DeterministicModel` dim 8, `ConstantModel` dim 4)
   ne matchent pas `all-mpnet-base-v2` (dim 768). → `RuntimeError`.
2. **`normalize_embeddings`** : `SentenceEmbedder.embed()` passe ce
   kwarg à `model.encode()`. Les fakes bloc 6 ne l'acceptent pas. →
   `TypeError`.

**Décision finale** : trois chemins d'encodage dans `SBERTRanker` :

- `embedder=` injecté → `SentenceEmbedder` (chemin moderne)
- `model_factory=` injecté → appel direct au modèle (chemin legacy
  bloc 6, **pas de validation de dim**, pas de
  `normalize_embeddings`)
- défaut → `SentenceEmbedder` avec cache
  `_cached_default_model_factory`

Le chemin legacy sera supprimé au bloc 8, quand les tests
`test_context_ranking_sbert.py` seront adaptés à `SentenceEmbedder`
(fakes retournant la bonne dim, `**kwargs` dans `encode`).

**Coût réel** : ~80 LOC de diff au lieu des ~40 annoncées. Le
bénéfice (cache unifié, validation de dim pour le chemin par défaut)
est acquis. La dette (chemin legacy) est **tracée** et reportée au
bloc 8.

---

## Blocages rencontrés (et résolus)

### Chantier 2 — VectorStore

- **`pre-commit` boucle sur 3 fichiers tests** (newlines manquants).
  Résolu par commit hygiène séparé (`bee0b8e`).
- **Bug de conception dans `VectorStore`** : `_ensure_available()`
  appelé en début de chaque méthode bloquait les tests avec fake
  client. Résolu par check déplacé dans `_ensure_client()`,
  conditionné à `_uses_default_factory`.
- **Pyright** : `vector_store_path="/tmp/fake"` (str) au lieu de
  `Path`. Corrigé.
- **Pylint** : `id` (redefined-builtin) + `import chromadb`
  (import-error). Corrigé par `# pylint: disable` ciblés.

### Chantier 3 — MemoryRetriever

- **Pyright** : `FakeStore` incompatible avec `VectorStoreProtocol`
  (« `list_ids` n'est pas présent »). Résolu par l'ajout de
  `list_ids` au Protocol **et** à `FakeStore` (option D, Protocols
  dès le départ).

### Chantier 4 — MemoryManager + CLI

- **`pre-commit` a stashé `manager.py`** (non stagé) mais pas
  `test_manager.py` (untracked) → pytest a vu une API incohérente
  → 9 échecs. Résolu par staging groupé (refactor + manager +
  tests) en un seul commit (`997fb81`).
- **`test_memory.py` créé au mauvais endroit** (`tests/memory/` au
  lieu de `tests/cli/`). Corrigé avant commit.

### Chantier 5 — Refactor SBERTRanker

- **Incompatibilité `model_factory`** : `SBERTRanker` attend
  `Callable[[str, str | None, bool], Any]`, `SentenceEmbedder` attend
  `Callable[[str], Any]`. Résolu par une lambda d'adaptation.
- **`normalize_embeddings`** : 4 tests cassés. Résolu par
  `_LegacyEncodeAdapter` (première tentative), puis par séparation
  legacy/moderne (solution finale).
- **Validation de dimension** : 3 tests cassés. Résolu par le chemin
  legacy (appel direct au modèle, pas de validation).

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Durée totale | ~8h (6 chantiers + hygiène + bench + doc) |
| Commits | 11 (`81708d6`, `6835efc`, `bee0b8e`, `b68c170`, `9f42571`, `52cf638`, `1fe02d2`, `997fb81`, `650b3a1`, `2235ced`, `aaad424`, `e3512c3`) |
| Tests ajoutés | 19 (config) + 19 (embed) + 19 (store) + 10 (retrieval) + 11 (manager) + 6 (CLI) = **84** |
| LOC src ajoutées | `config.py` (~250) + `embedding.py` (~250) + `vector_store.py` (~395) + `retrieval.py` (~250) + `manager.py` (~180) + `cli/memory.py` (~150) = **~1475** |
| LOC tests ajoutées | `test_config.py` (~250) + `test_embedding.py` (~230) + `test_vector_store.py` (~340) + `test_retrieval.py` (~254) + `test_manager.py` (~220) + `test_memory.py` (~120) = **~1414** |
| Suite complète | **2976 passed, 1 deselected** (intégration Chroma) |
| Pyright | 0 errors |
| Pylint | 10/10 |
| Pre-commit | 8/8 |

---

## Leçons apprises (fin de bloc 7)

### Ce qui a bien marché

- **L1 (factories injectables)** : `model_factory`, `client_factory`,
  `retriever`, `short_term` — aucun test unitaire ne touche GPU,
  disque ou réseau. La suite complète tourne en **22s**, pas 5 min.
- **L2 (lazy loading)** : `SentenceEmbedder`, `VectorStore`,
  `SBERTRanker` — aucun chargement à la construction. `forge memory
  stats` sur un store vide ne charge pas 440 MB de modèle.
- **L4 (strict en bas, résilient en haut)** : `MemoryRetriever` strict,
  `MemoryManager` résilient. Miroir de `CONTEXT.md` (`build_ranker`
  strict, `ContextManager` résilient).
- **L6 (commit atomique)** : 11 commits, chacun revertable
  indépendamment. Le commit groupé `997fb81` (manager + tests +
  refactor) était une exception assumée — sans lui, le hook pytest
  cassait.
- **Protocols** (L1) : `EmbedderProtocol` et `VectorStoreProtocol`
  évitent l'héritage des classes concrètes dans les tests. Pyright
  valide, zéro `type: ignore`.

### Ce qui a moins bien marché

- **Estimation initiale du chantier 5** : « 45 min, no behavior
  change ». Réalité : ~2h, séparation legacy/moderne nécessaire. Le
  doc `chantier_5.md` a sous-estimé l'incompatibilité
  `SentenceEmbedder` ↔ tests bloc 6.
- **D-REF-3 et D-REF-4 étaient incompatibles** dans le plan initial :
  supprimer `_cached_default_model_factory` **casse**
  `TestModelCaching`, et D-REF-4 exige « 0 test modifié ». Il a fallu
  trancher en faveur de D-REF-4 (garder la façade, marquer
  dépréciée, reporter au bloc 8).
- **Deux caches de modèles** coexistent (`SBERTRanker.lru_cache` et
  `SentenceEmbedder._ensure_model()`). Un `SBERTRanker` +
  `MemoryRetriever` dans le même process chargent deux copies du
  même modèle (~880 MB pour mpnet). À unifier au bloc 8.

### Ce qu'on fera différemment au bloc 8

- **Tester l'API cible avant d'annoncer un refactor** : lancer un
  mini-spike `SentenceEmbedder` ↔ `SBERTRanker` **avant** de
  rédiger le doc de chantier. Une heure de spike économise deux
  heures de refactor.
- **Vérifier la cohérence des décisions** avant de commencer : D-REF-3
  et D-REF-4 se contredisaient, ça aurait dû être repéré à la
  rédaction du doc.
- **Unifier les caches de modèles** : un seul `SentenceEmbedder`
  partagé entre `SBERTRanker` et `MemoryRetriever`, via un cache
  process-wide.

---

## État final du bloc 7

- ✅ `SentenceEmbedder` (core/embedding.py) — primitive neutre
- ✅ `VectorStore` (memory/vector_store.py) — ChromaDB persistant
- ✅ `MemoryRetriever` (memory/retrieval.py) — top-k strict
- ✅ `MemoryManager` (memory/manager.py) — court + long-terme
- ✅ `forge memory` (cli/commands/memory.py) — 5 sous-commandes
- ✅ `SBERTRanker` refactoré (chemin par défaut = `SentenceEmbedder`)
- ✅ `docs/MEMORY.md` — guide utilisateur + archi

**HEAD final** : `e3512c3`, à jour avec `origin/master`.
