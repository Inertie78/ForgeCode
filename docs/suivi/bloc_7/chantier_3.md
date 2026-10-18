# Bloc 7 — Chantier 3 : MemoryRetriever

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 1h30
**Dépendances** : chantiers 1 (embedder), 2 (store)

---

## Objectif

Créer `memory/retrieval.py` : combine `SentenceEmbedder` et
`VectorStore` pour une recherche sémantique top-k, et expose
`remember` / `search` / `forget` au reste du système.

---

## Décisions actées

| # | Décision |
|---|----------|
| D-RET-1 | `MemoryRetriever(embedder, store)` — injection stricte des deux deps. Pas de construction interne. |
| D-RET-2 | `remember(text, metadata) -> str` : l'id est **généré** (`uuid4().hex`). L'appelant n'invente pas d'id. |
| D-RET-3 | `remember_with_id(id, text, metadata)` pour les cas où l'appelant a un id (import, migration). |
| D-RET-4 | `is_available()` = `embedder.is_available() and store.is_available()`. Pas de flag caché. |
| D-RET-5 | **Strict** (L4). `search()` lève `RuntimeError` si indisponible. La résilience vit dans `MemoryManager` (chantier 4). |
| D-RET-6 | `search()` sur corpus vide → `[]` (cas légitime, pas d'erreur). |
| D-RET-7 | Le retriever ne gère **pas** la config : il reçoit `top_k` par appel. `MemoryConfig.top_k` est le défaut côté `MemoryManager`. |

---

## Livrables

### Fichiers créés

- **`src/forgecode/memory/retrieval.py`** (~100 LOC)
  - `MemoryRetriever` : `__init__(embedder, store)`, `is_available()`,
    `remember(text, metadata) -> str`, `remember_with_id(id, text, metadata)`,
    `search(query, top_k) -> list[SearchHit]`, `forget(id)`, `count()`, `clear()`

- **`tests/memory/test_retrieval.py`** (~8 tests)
  - `remember` retourne un id non vide
  - `remember` puis `search` retrouve l'élément
  - `search(top_k)` respecté
  - `search` sur corpus vide → `[]`
  - `search` lève si indisponible (embedder ou store)
  - `forget` retire
  - `clear` vide
  - `count` cohérent

### Fichiers modifiés

- **Aucun.**

---

## Signature

```python
class MemoryRetriever:
    def __init__(
        self,
        embedder: SentenceEmbedder,
        store: VectorStore,
    ) -> None: ...

    def is_available(self) -> bool: ...
    def remember(self, text: str, metadata: dict) -> str: ...
    def remember_with_id(self, id: str, text: str, metadata: dict) -> None: ...
    def search(self, query: str, top_k: int = 5) -> list[SearchHit]: ...
    def forget(self, id: str) -> None: ...
    def count(self) -> int: ...
    def clear(self) -> None: ...
```

---

## Critères de validation

- [ ] `retrieval.py` créé
- [ ] `remember` génère l'id, `remember_with_id` respecte l'id donné
- [ ] `search` respecte `top_k`
- [ ] `search` lève `RuntimeError` si indisponible
- [ ] Tests verts
- [ ] Pre-commit 8/8

---

## Commit

```
feat(memory): MemoryRetriever (top-k, strict, id generating)
```

---

## Journal

À remplir : décisions D-RET-1 à 7, métriques.
