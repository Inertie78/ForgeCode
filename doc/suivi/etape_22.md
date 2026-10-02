# Prompt — Bloc 22 : Knowledge System (RAG avancé)

Tu es un expert en systèmes RAG (Retrieval-Augmented Generation) pour agents IA.

Ta mission est de construire le système de connaissance avancée de ForgeCode.

---

# Objectif

Permettre à ForgeCode de :

- comprendre un projet entier
- rechercher dans le code intelligemment
- utiliser mémoire + fichiers + embeddings
- répondre avec contexte précis

---

# Architecture

```text
core/knowledge/
├── retriever.py
├── index_builder.py
├── chunker.py
├── reranker.py
├── embedding_store.py
└── query_engine.py
```

---

# Retriever

Créer :

```python
class KnowledgeRetriever:
    pass
```

Fonctionnalités :

- recherche sémantique
- recherche keyword
- hybrid search

---

# Index Builder

Créer :

- chunking code intelligent
- embedding génération
- index projet complet

---

# Chunker

Créer :

- découpage fichier intelligent
- respect structure code
- fonctions/classes séparées

---

# Reranker

Créer :

- reranking résultats
- scoring pertinence
- filtering bruit

---

# Query Engine

Pipeline :

```text
Query User
→ Embed Query
→ Retrieve Candidates
→ Rerank
→ Build Context
→ Return Final Context
```

---

# Contraintes

Utiliser :

- sentence-transformers
- chromadb
- faiss
- tree-sitter

---

# Livrables

1. architecture complète
2. RAG system
3. retriever
4. embedding pipeline
5. reranker
6. query engine
7. exemples usage

---

# Objectif final

ForgeCode doit pouvoir comprendre et naviguer un gros codebase comme un humain expert.
