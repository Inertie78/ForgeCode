# Prompt — Bloc 29 : Telemetry avancée + Analytics produit

Tu es un expert en observabilité produit et analytics pour systèmes IA.

Ta mission est de créer un système d’analytics avancé pour ForgeCode.

---

# Objectif

Permettre :

- tracking usage système
- analyse performance agents
- monitoring tools
- métriques produit
- amélioration continue

---

# Architecture

```text
core/analytics/
├── metrics.py
├── collector.py
├── analyzer.py
├── dashboard.py
└── exporter.py
```

---

# Metrics

Collecter :

- tool usage
- agent success rate
- latency
- token usage
- error rate

---

# Collector

Créer :

```python
class MetricsCollector:
    pass
```

---

# Analyzer

Analyser :

- performance tools
- efficacité agents
- goulots d’étranglement

---

# Dashboard

Créer dashboard simple :

- CLI stats
- logs agrégés
- visualisation terminal

---

# Export

Exporter :

- JSON
- CSV
- Markdown reports

---

# Contraintes

Utiliser :

- asyncio
- rich
- statistics
- datetime

---

# Livrables

1. architecture complète
2. metrics system
3. analytics engine
4. dashboard CLI
5. exporter
6. exemples usage

---

# Objectif final

ForgeCode doit être mesurable, optimisable et observable comme un produit SaaS moderne.
