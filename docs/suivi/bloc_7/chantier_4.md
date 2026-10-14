# Bloc 7 — Chantier 4 : Intégration MemoryManager + doc

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 2h
**Dépendances** : chantiers 1 à 3

---

## Objectif

Brancher la mémoire long-terme dans `MemoryManager` sans casser
la rétrocompatibilité. Produire `docs/MEMORY.md`.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `MemoryManager` par défaut = court-terme seul (rétrocompat strict) |
| 2 | Long-terme activé par `MemoryConfig(enable_long_term=True)` |
| 3 | `MemoryConfig` ajouté dans `core/config.py` |
| 4 | Si dépendances absentes et `enable_long_term=True` : warning, fallback court-terme |
| 5 | Les tests existants passent sans modification |

---

## Livrables

### Fichiers à modifier

**`src/forgecode/core/config.py`**

Ajouter :

- `MemoryConfig` : dataclass avec
  - `enable_long_term: bool = False`
  - `storage_path: str = ".forgecode/memory"`
  - `collection: str = "default"`
  - `embedding_model: str = "all-MiniLM-L6-v2"`
  - `top_k: int = 5`
- Intégration dans `Settings` via un champ `memory: MemoryConfig`

**`src/forgecode/memory/manager.py`**

- `MemoryManager.__init__` : accepte
  `config: MemoryConfig | None = None`
- Si `config is None` ou `enable_long_term=False` :
  comportement actuel (court-terme seul)
- Sinon : instancie `EmbeddingManager`, `VectorStore`,
  `MemoryRetriever`
- Ajoute propriété `long_term: MemoryRetriever | None`
- Ajoute méthode `remember_long_term(id, text, metadata)` qui
  délègue si disponible, sinon warning + no-op

**`src/forgecode/memory/__init__.py`**

- exporter `MemoryManager`, `EmbeddingManager`, `VectorStore`,
  `MemoryRetriever`

### Fichiers à créer

**`tests/memory/test_manager.py`**

Tests :

- `MemoryManager()` par défaut : court-terme seul (rétrocompat)
- `MemoryManager(config=MemoryConfig(enable_long_term=True))` :
  long-terme disponible si dépendances présentes
- `remember_long_term` no-op si long-terme absent
- aucune régression sur les tests existants

**`docs/MEMORY.md`**

Sections :

1. Vue d'ensemble
2. Mémoire court-terme (existant)
3. Mémoire long-terme :
   - `EmbeddingManager`
   - `VectorStore` (ChromaDB)
   - `MemoryRetriever`
4. `MemoryConfig`
5. Exemples d'usage
6. Limites et pistes futures

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/config.py`
2. `src/forgecode/memory/manager.py`
3. `src/forgecode/memory/short_term.py`
4. `src/forgecode/memory/embeddings.py`
5. `src/forgecode/memory/vector_store.py`
6. `src/forgecode/memory/retrieval.py`
7. `tests/memory/test_embeddings.py`
8. `tests/memory/test_vector_store.py`
9. `tests/memory/test_retrieval.py`

---

## Commit cible

```
feat(memory): wire long-term memory into MemoryManager + MEMORY.md
```

---

## Critères de validation

- [ ] `MemoryConfig` dans `core/config.py`
- [ ] `MemoryManager` accepte la config
- [ ] Rétrocompatibilité stricte (config absente = court-terme seul)
- [ ] `docs/MEMORY.md` complet
- [ ] Tests existants + nouveaux passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
