# Bloc 7 — Chantier 2 : Vector store (ChromaDB)

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 3h
**Dépendances** : chantier 1

---

## Objectif

Créer `memory/vector_store.py` : un wrapper persistant autour de
ChromaDB pour stocker et rechercher des vecteurs par similarité.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | ChromaDB en mode `PersistentClient` (données sur disque) |
| 2 | Répertoire par défaut : `.forgecode/memory/` |
| 3 | Collection par défaut : `default` |
| 4 | Interface : `add`, `search`, `delete`, `count` |
| 5 | Fallback dégradé : no-op si ChromaDB absent |
| 6 | Métadonnées libres (dict JSON-sérialisable) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/memory/vector_store.py`**

Contenu :

- `VectorStoreConfig` : dataclass avec
  - `path: str = ".forgecode/memory"`
  - `collection: str = "default"`
- `VectorStore` :
  - `__init__(config: VectorStoreConfig | None = None)`
  - `is_available() -> bool`
  - `add(id: str, vector: list[float], metadata: dict) -> None`
  - `add_batch(items: list[tuple[str, list[float], dict]]) -> None`
  - `search(vector: list[float], top_k: int = 5) -> list[SearchHit]`
  - `delete(id: str) -> None`
  - `count() -> int`
  - `clear() -> None`
- `SearchHit` : dataclass frozen avec `id`, `score`, `metadata`

**`tests/memory/test_vector_store.py`**

Tests :

- store créé si dépendance présente
- store non disponible si ChromaDB absent
- `add` puis `search` retourne le bon élément
- `search` avec `top_k` respecté
- `delete` retire l'élément
- `count` reflète l'état
- `clear` vide la collection
- persistence : nouveau store → mêmes données

### Fichiers à modifier

Aucun (extra déjà ajouté au chantier 1).

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/logger.py`
2. `src/forgecode/core/constants.py` (pour `PROJECT_ROOT`)
3. `pyproject.toml`

---

## Commit cible

```
feat(memory): add persistent VectorStore (ChromaDB)
```

---

## Critères de validation

- [ ] `vector_store.py` créé
- [ ] Persistence vérifiée entre deux instances
- [ ] Fallback dégradé si ChromaDB absent
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
