# Bloc 7 — Chantier 3 : MemoryRetriever

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 2h30
**Dépendances** : chantiers 1, 2

---

## Objectif

Créer `memory/retrieval.py` : un retriever qui combine
`EmbeddingManager` et `VectorStore` pour une recherche sémantique
top-k.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `MemoryRetriever` reçoit les deux dépendances par injection |
| 2 | Méthode principale : `search(query: str, top_k: int = 5)` |
| 3 | Méthode d'ajout : `remember(text: str, metadata: dict)` |
| 4 | Scoring : cosinus (via ChromaDB) |
| 5 | Fallback : retourne liste vide si dépendances absentes |

---

## Livrables

### Fichiers à créer

**`src/forgecode/memory/retrieval.py`**

Contenu :

- `MemoryRetriever` :
  - `__init__(embedder: EmbeddingManager, store: VectorStore)`
  - `is_available() -> bool`
  - `remember(id: str, text: str, metadata: dict) -> None`
  - `search(query: str, top_k: int = 5) -> list[SearchHit]`
  - `forget(id: str) -> None`
  - `count() -> int`
  - `clear() -> None`

**`tests/memory/test_retrieval.py`**

Tests :

- `remember` puis `search` retrouve l'élément
- `search` respecte `top_k`
- `forget` retire l'élément
- `clear` vide
- `count` cohérent
- fallback : non disponible si embedder ou store absent

### Fichiers à modifier

Aucun.

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/memory/embeddings.py`
2. `src/forgecode/memory/vector_store.py`
3. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(memory): add MemoryRetriever (top-k semantic search)
```

---

## Critères de validation

- [ ] `retrieval.py` créé
- [ ] Tests passent
- [ ] Fallback dégradé
- [ ] Pre-commit 7/7

---

## Journal

(vide)
