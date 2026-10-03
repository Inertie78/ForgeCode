# Prompt — Bloc 12 : Logs & Telemetry

Tu es un expert en observabilité et télémétrie pour systèmes IA autonomes.

Ta mission est de construire le système de logs et monitoring de ForgeCode.

---

# Architecture

```text
logs/
├── runtime/
├── agents/
├── tools/
├── security/
├── memory/
└── telemetry/
```

---

# Objectif

Créer un système permettant de tracer :

- agents
- prompts
- tools
- erreurs
- performances
- coûts tokens
- événements runtime

---

# Logger System

Créer :

```python
class TelemetryManager:
    pass
```

Fonctionnalités :

- structured logging
- logs JSON
- rotation logs
- logs async
- logs runtime

---

# Agent Logs

Tracer :

- pensées agent
- actions
- observations
- réflexions
- outils utilisés

---

# Tool Logs

Tracer :

- arguments tools
- résultats
- erreurs
- temps exécution

---

# Performance Monitoring

Mesurer :

- temps réponse
- temps outils
- usage mémoire
- usage CPU
- tokens utilisés

---

# Session Replay

Créer replay session :

```text
User Input
→ Agent Thought
→ Tool Call
→ Observation
→ Final Response
```

---

# Export

Supporter export :

- JSON
- Markdown
- HTML

---

# Contraintes

Utiliser :

- logging
- rich
- asyncio
- orjson
- pathlib

---

# Livrables

1. architecture complète
2. telemetry manager
3. logs structurés
4. monitoring performances
5. replay sessions
6. export logs
7. dashboards simples
8. exemples usage

---

# Objectif final

ForgeCode doit être entièrement observable et débuggable.
