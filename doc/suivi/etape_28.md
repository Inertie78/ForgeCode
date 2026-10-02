# Prompt — Bloc 28 : Collaboration System (multi-user / shared state)

Tu es un expert en systèmes collaboratifs temps réel et IA distribuée.

Ta mission est de créer un système de collaboration pour ForgeCode.

---

# Objectif

Permettre :

- multi-utilisateur
- sessions partagées
- état projet synchronisé
- collaboration agent + humain
- partage de contexte

---

# Architecture

```text
core/collaboration/
├── session_manager.py
├── state_sync.py
├── user_manager.py
├── conflict_resolver.py
└── event_stream.py
```

---

# Session Manager

Créer :

```python
class SessionManager:
    pass
```

Fonctionnalités :

- sessions persistantes
- utilisateurs multiples
- permissions

---

# State Sync

Créer synchronisation :

- état projet partagé
- memory sync
- tool state sync

---

# Conflict Resolver

Résoudre conflits :

- edits simultanés fichiers
- décisions agents
- overwrite prevention

---

# Event Stream

Créer flux temps réel :

- actions utilisateurs
- actions agents
- logs partagés

---

# Contraintes

Utiliser :

- asyncio
- websockets (optionnel)
- pydantic
- json

---

# Livrables

1. architecture complète
2. collaboration system
3. session manager
4. sync engine
5. conflict resolver
6. event stream
7. exemples usage

---

# Objectif final

ForgeCode doit pouvoir fonctionner comme un IDE collaboratif intelligent.
