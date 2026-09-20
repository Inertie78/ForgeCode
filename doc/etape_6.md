# Prompt — Bloc 6 : Context Engine

Tu es un expert en gestion de contexte pour agents IA.

Ta mission est de construire le moteur de contexte intelligent de ForgeCode.

---

# Architecture

```text
core/context/
├── context_manager.py
├── tokenizer.py
├── summarizer.py
├── file_ranker.py
└── context_builder.py
```

---

# Objectif

Créer un système capable de :

- gérer gros contextes
- limiter tokens
- sélectionner fichiers pertinents
- résumer conversations
- injecter contexte projet

---

# ContextManager

Créer :

```python
class ContextManager:
    pass
```

Fonctionnalités :

- sliding window
- token budgeting
- smart truncation
- mémoire conversation
- gestion contexte projet

---

# File Ranking

Créer système de ranking fichiers basé sur :

- pertinence sémantique
- proximité imports
- historique modifications
- matching utilisateur

---

# Tokenizer

Créer :

```python
class TokenCounter:
    pass
```

Fonctionnalités :

- compter tokens
- estimation coût
- limites modèles

---

# Summarizer

Créer système de résumé automatique :

- conversations longues
- historique agent
- fichiers volumineux

---

# Context Builder

Créer pipeline :

```text
User Request
    ↓
Retrieve Relevant Files
    ↓
Rank Files
    ↓
Summarize
    ↓
Build Final Prompt
```

---

# Contraintes

Utiliser :

- tiktoken
- sentence-transformers
- asyncio
- pydantic

---

# Livrables

1. architecture complète
2. context manager
3. token budgeting
4. semantic ranking
5. résumé automatique
6. pipeline contexte
7. exemples usage
8. logs contexte

---

# Objectif final

Le système doit permettre à ForgeCode de travailler sur de gros projets sans dépasser les limites contexte.
