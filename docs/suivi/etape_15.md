# Prompt — Bloc 15 : Tests & Quality

Tu es un expert QA spécialisé dans les systèmes IA et architectures Python complexes.

Ta mission est de construire toute l’infrastructure de tests et qualité de ForgeCode.

---

# Architecture

```text
tests/
├── unit/
├── integration/
├── e2e/
├── fixtures/
├── mocks/
└── benchmarks/
```

---

# Objectif

Créer un système complet permettant de garantir :

- stabilité
- sécurité
- performance
- maintenabilité
- robustesse

---

# Tests unitaires

Créer tests pour :

- tools
- agents
- mémoire
- contexte
- runtime
- sécurité

---

# Tests intégration

Tester :

- agent + tools
- mémoire + retrieval
- runtime + scheduler
- CLI + streaming

---

# End-to-End

Créer scénarios complets :

```text
User Goal
→ Planning
→ Tool Calls
→ File Modification
→ Validation
→ Final Response
```

---

# Fixtures

Créer fixtures :

- faux projets Python
- faux repositories Git
- faux contextes
- mocks modèles IA

---

# Benchmarks

Créer benchmarks :

- vitesse tools
- temps réponse agents
- usage mémoire
- token throughput

---

# Quality Tools

Configurer :

- pytest
- mypy
- ruff
- black

---

# CI Ready

Créer structure compatible :

- GitHub Actions
- GitLab CI
- Docker testing

---

# Contraintes

Utiliser :

- pytest
- asyncio
- unittest.mock
- tempfile

---

# Livrables

1. architecture complète
2. tests unitaires
3. tests intégration
4. tests e2e
5. fixtures
6. benchmarks
7. quality tooling
8. exemples CI

---

# Objectif final

ForgeCode doit avoir un niveau qualité production professionnelle.
