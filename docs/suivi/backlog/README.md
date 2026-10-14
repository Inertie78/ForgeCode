# Backlog — Blocs optionnels

Ce dossier référence les blocs non prioritaires de la roadmap.
Ils ne seront traités que si un besoin concret émerge.

Chaque bloc est résumé ici en une ligne. Un dossier dédié ne sera
créé qu'au moment où on décidera de le traiter.

---

## Blocs à considérer (valeur/effort correct)

| Bloc | Titre | Durée | Décision |
|------|-------|-------|----------|
| 27 | Error Recovery | 15h | à considérer |
| 11 | Plugin System | 20h | à considérer |
| 20 | Final Integration | 20h | à faire à la fin |
| 21 | DX & CLI UX | 25h | après bloc 30 |
| 14 | TUI avancée | 30h | à considérer |
| 17 | Performance | 20h | à considérer |
| 18 | Deployment | 15h | selon besoin |
| 25 | Config avancée | 15h | plus tard |

---

## Blocs YAGNI (à réévaluer)

| Bloc | Titre | Durée | Raison |
|------|-------|-------|--------|
| 26 | Workflows DSL | 25h | Cas d'usage pas démontrés |
| 12 | Telemetry | 15h | Logs suffisent |
| 13 | Autonomous Runtime | 30h | Orchestrateur fait déjà |
| 16 | Plugin avancé | 30h | Dépend du bloc 11 |
| 22 | RAG avancé | 25h | Bloc 7 suffit |

---

## Blocs skip (ne pas traiter)

| Bloc | Titre | Raison |
|------|-------|--------|
| 19 | Self-Improving | Hype, faible valeur réelle |
| 23 | Tool Intelligence | LLM fait déjà le choix |
| 28 | Collaboration | Hors scope local |
| 29 | Analytics | Bench suffit |

---

## Règle de réévaluation

Un bloc du backlog peut être promu en vague C si :

1. Un besoin concret est identifié (bug, manque UX, demande utilisateur)
2. L'effort est compatible avec une session
3. L'impact est mesurable

Sinon, il reste dans le backlog.
