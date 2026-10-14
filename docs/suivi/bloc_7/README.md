# Bloc 7 — Memory long-terme

**Statut** : à démarrer
**Objectif** : mémoire persistante projet, RAG simplifié
**Durée estimée** : 10h (4 chantiers)
**Dépendances** : bloc 6 (terminé)

---

## Contexte

Aujourd'hui, ForgeCode n'a qu'une mémoire court-terme
(`ShortTermMemory`, Bloc 4). Il manque :

- persistance entre sessions
- recherche sémantique dans l'historique
- mémoire projet (décisions, patterns, erreurs fréquentes)

Ce bloc ajoute une mémoire long-terme basée sur un vector store.

---

## État actuel

- `memory/__init__.py` : OK (vide)
- `memory/manager.py` : OK (`MemoryManager` → `ShortTermMemory`)
- `memory/short_term.py` : OK (ReAct events)

## Ce qui manque

- `memory/embeddings.py` : embeddings locaux
- `memory/vector_store.py` : vector store persistant
- `memory/retrieval.py` : recherche sémantique top-k
- Extension de `MemoryManager` pour brancher long-terme + court-terme

---

## Les 4 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | Embeddings locaux | `memory/embeddings.py` | 2h30 |
| 2 | Vector store (ChromaDB) | `memory/vector_store.py` | 3h |
| 3 | MemoryRetriever | `memory/retrieval.py` | 2h30 |
| 4 | Intégration MemoryManager | modif `memory/manager.py`, `config.py` | 2h |

Ordre validé : 1 → 2 → 3 → 4.

---

## Architecture cible

```
memory/
├── __init__.py
├── manager.py          # orchestre court-terme + long-terme
├── short_term.py       # existant (ReAct events)
├── embeddings.py       # EmbeddingManager (sentence-transformers lazy)
├── vector_store.py     # VectorStore (ChromaDB)
└── retrieval.py        # MemoryRetriever (top-k)
```

---

## Décisions actées (bloc 7)

| # | Décision | Raison |
|---|----------|--------|
| 1 | ChromaDB (pas FAISS) | Persistance native, pas de sérialisation manuelle |
| 2 | sentence-transformers en extra `[memory]` | Cohérent avec bloc 6 extra `[semantic]` |
| 3 | Modèle par défaut : `all-MiniLM-L6-v2` | Même modèle que SBERTRanker |
| 4 | Chargement lazy de l'embedder | Pas de coût au boot si non utilisé |
| 5 | Fallback dégradé si dépendances absentes | ForgeCode doit démarrer sans `[memory]` |
| 6 | Rétrocompatibilité stricte : `MemoryManager` par défaut = court-terme seul | Aucune régression |

---

## Contraintes

- Rétrocompatibilité stricte : aucun test existant ne doit casser
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique

---

## Documentation cible

`docs/MEMORY.md` sera produit en fin de bloc (inclus dans le
chantier 4 comme tâche secondaire).

---

## Journal

Voir `journal.md`.
