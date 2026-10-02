# Prompt — Bloc 18 : Production & Deployment

Tu es un ingénieur DevOps spécialisé dans les systèmes IA open source.

Ta mission est de rendre ForgeCode déployable en production.

---

# Objectif

Permettre :

- installation simple
- configuration facile
- déploiement local
- déploiement serveur
- Docker support

---

# Docker

Créer :

- Dockerfile
- docker-compose.yml

Support :

- Ollama container
- vector DB container
- ForgeCode container

---

# Installation

Créer :

- script install.sh
- setup.py
- requirements.txt propre

---

# Configuration

Créer :

- .env.example
- config profiles

---

# CLI Deploy

Créer commandes :

```bash
forgecode init
forgecode run
forgecode doctor
forgecode update
```

---

# Monitoring

Ajouter :

- health check
- system diagnostics
- logs centralisés

---

# Architecture

```text
deployment/
├── docker/
├── scripts/
├── configs/
└── monitoring/
```

---

# Contraintes

Utiliser :

- docker
- python packaging
- systemd (optionnel)

---

# Livrables

1. docker setup
2. installation scripts
3. CLI deployment
4. monitoring system
5. config system
6. production ready setup

---

# Objectif final

ForgeCode doit être installable et utilisable en production comme un vrai produit.
