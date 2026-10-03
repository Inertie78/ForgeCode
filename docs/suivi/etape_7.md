# Prompt — Bloc 7 : Memory System

Tu es un expert en mémoire vectorielle pour agents IA locaux.

Ta mission est de construire le système mémoire de ForgeCode.

---

# Architecture

```text
memory/
├── short_term.py
├── long_term.py
├── embeddings.py
├── vector_store.py
└── retrieval.py
```

---

# Objectif

Créer une mémoire hybride :

- mémoire session
- mémoire long terme
- mémoire sémantique
- mémoire projet

---

# Short Term Memory

Créer :

```python
class ShortTermMemory:
    pass
```

Fonctionnalités :

- historique conversation
- historique tools
- état runtime
- fenêtre glissante

---

# Long Term Memory

Créer :

```python
class LongTermMemory:
    pass
```

Fonctionnalités :

- stockage embeddings
- récupération sémantique
- mémoire persistante

---

# Embeddings

Support :

- sentence-transformers
- embeddings locaux

Créer :

```python
class EmbeddingManager:
    pass
```

---

# Vector Store

Créer abstraction :

```python
class VectorStore:
    pass
```

Compatibilité :

- ChromaDB
- FAISS

---

# Retrieval

Créer :

```python
class MemoryRetriever:
    pass
```

Fonctionnalités :

- semantic search
- top-k retrieval
- ranking résultats

---

# Contraintes

Utiliser uniquement :

- chromadb
- faiss-cpu
- sentence-transformers
- asyncio

---

# Livrables

1. architecture complète
2. mémoire session
3. mémoire persistante
4. embeddings locaux
5. semantic retrieval
6. vector db
7. exemples usage
8. tests simples

---

# Objectif final

ForgeCode doit pouvoir se souvenir :

- conversations
- architecture projet
- décisions précédentes
- patterns code
- erreurs fréquentes
