# Prompt — Bloc 27 : Error Recovery & Debug Intelligence

Tu es un expert en debugging automatique et systèmes auto-réparants.

Ta mission est de construire le système de récupération d’erreurs de ForgeCode.

---

# Objectif

Permettre :

- détection automatique d’erreurs
- analyse root cause
- auto-fix intelligent
- retry sécurisé
- rollback système

---

# Architecture

```text
core/recovery/
├── error_handler.py
├── debugger.py
├── root_cause_analyzer.py
├── retry_engine.py
├── rollback_manager.py
└── fix_suggester.py
```

---

# Error Handler

Créer :

```python
class ErrorHandler:
    pass
```

Fonctionnalités :

- capture erreurs globales
- classification erreurs
- routing vers debugger

---

# Root Cause Analyzer

Analyser :

- stack traces
- logs
- tool outputs
- agent decisions

---

# Fix Suggester

Proposer :

- patch code
- correction tool
- retry plan

---

# Retry Engine

Créer :

- retry intelligent
- exponential backoff
- alternative strategies

---

# Rollback Manager

Créer :

- snapshot système
- revert changes
- restore files

---

# Contraintes

Utiliser :

- traceback
- logging
- asyncio
- difflib

---

# Livrables

1. architecture complète
2. error handler
3. root cause analysis
4. retry system
5. rollback system
6. fix suggestions
7. exemples usage

---

# Objectif final

ForgeCode doit être capable de se réparer lui-même dans la plupart des cas.
