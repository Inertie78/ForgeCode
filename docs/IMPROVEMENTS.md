# Improvements — Backlog

Points d'amélioration identifiés, à traiter au fil de l'eau.

**Ne pas transformer cette liste en roadmap.**
C'est un **réservoir** où piocher selon l'envie et les besoins.

**Règle** : on n'ajoute rien à cette liste tant que la vague B
(blocs 6, 7, 8, 9, 10, 15, 24, 30) n'est pas terminée.

---

## Priorité 1 — après bloc 6, avant bloc 7

Ces points améliorent le confort de développement et la
compréhension du projet. À faire **une fois le bloc 6 fini**.

### Documentation

- [ ] **`CONTRIBUTING.md`** : formaliser les conventions
  - Convention de commit (déjà en place : `feat(scope): ...`)
  - Règle des 500 LOC
  - Un chantier = un commit atomique
  - Pre-commit 7/7 obligatoire
  - Toute dette fermée = un commit
  - **Temps** : 30 min

- [ ] **`docs/ARCHITECTURE.md`** : vue d'ensemble
  - Diagramme ASCII du flux de données
  - Comment `handle()` traverse les blocs
  - État partagé : `ctx.data` vs `ctx.metadata` vs `orch.state`
  - **Temps** : 1h

- [ ] **`docs/ERRORS.md`** : politique d'erreur LLM unifiée
  - Combien de retries par défaut ?
  - Fallback sur un autre modèle ?
  - Timeout par type d'appel
  - Budget tokens par requête
  - **Temps** : 30 min

- [x] **`docs/VSCODE_SETUP.md`** : config Continue.dev + Ollama
  - Installation Continue.dev
  - Config chat (qwen2.5-coder:14b ou deepseek-coder-v2:16b)
  - Config autocomplete (qwen2.5-coder:1.5b, à installer)
  - Config embeddings (nomic-embed-text)
  - Politique VRAM (mono-instance)
  - **Temps** : 1h

### Outillage

- [ ] **`make smoke`** : test rapide < 30s
  - Sélection de ~30 tests critiques
  - Utilisable à chaque commit local
  - **Temps** : 30 min

- [ ] **`forgecode status`** (sera dans bloc 30)
  - Agrège : tests, coverage, lint, dettes, blocs
  - Sortie colorée Rich
  - **Temps** : 1h30 (dans bloc 30)

### Dette active (déjà dans BUGS.md)

- [ ] **#34 async_conversion** : décision après bench
- [ ] **#29-ter** : redondance des setups hérités dans auto_refactor

---

## Priorité 2 — après bloc 15 (tests & quality)

Ces points touchent à l'observabilité et à la robustesse.

### Observabilité

- [ ] **Bloc 12 réduit** (5h au lieu de 15h)
  - `contextvars`-based trace ID (suivi bout en bout)
  - `MetricsCollector` minimal (tokens, temps par agent)
  - Export JSON dans `logs/metrics/`
  - **Raison** : débugger les E2E devient trivial
  - **Temps** : 5h

- [ ] **Tracing des requêtes**
  - Chaque `handle()` génère un ID unique
  - Tous les logs portent l'ID
  - Permet de filtrer par requête
  - **Temps** : 2h

### Robustesse

- [ ] **Kill switch global**
  - Budget temps par requête (déjà dans test script)
  - Budget itérations par agent (planner, debugger)
  - Configurable via `config/settings.json`
  - **Temps** : 2h

- [ ] **Validation Pydantic stricte des sorties LLM**
  - Schémas stricts pour planner, reviewer, debugger
  - Rejet si sémantiquement invalide
  - **Temps** : 3h

- [ ] **Tests de performance** (non-régression)
  - `handle()` < X secondes sur une tâche donnée
  - Une requête consomme < N tokens
  - Échec si dépassement
  - **Temps** : 2h

### Tests

- [ ] **Bench de régression** (déjà dans bloc 15)
  - Mesure le temps d'exécution de la suite
  - Alerte si +20% vs baseline
  - **Temps** : 3h

---

## Priorité 3 — plus tard / si besoin

Ces points sont des optimisations UX. À faire si tu les
ressens douloureusement.

### UX chat

- [ ] **`/undo`** : restaure l'état avant le dernier patch
  - Utilise `FileBackupManager` existant
  - **Temps** : 1h

- [ ] **`/explain`** : affiche le raisonnement des agents
  - Planner : "j'ai décomposé car..."
  - Coding : "j'ai utilisé ast_edit car..."
  - Reviewer : "j'ai approuvé car..."
  - **Temps** : 3h

- [ ] **`/dry-run <prompt>`** : génère le plan sans l'exécuter
  - Affiche le plan, demande confirmation
  - Puis exécute si OK
  - **Temps** : 2h

- [ ] **`/replay <session_id>`** : rejoue une session
  - Persistance dans `.forgecode/history/`
  - Relance avec les mêmes inputs
  - **Temps** : 3h

### Persistance

- [ ] **`.forgecode/history.json`** : persistance des sessions
  - Reprise après fermeture
  - Historique consultable
  - **Temps** : 2h

### Doc utilisateur

- [ ] **`docs/RUNBOOK.md`** : guide de debugging
  - Checklist quand un E2E échoue
  - Checklist quand un modèle ne charge pas
  - Checklist quand pre-commit casse
  - **Temps** : 1h

### Blocs optionnels (vague C)

- [ ] **Bloc 27 allégé** : Error Recovery (15h)
- [ ] **Bloc 11** : Plugin System (20h)
- [ ] **Bloc 20** : Final Integration (20h)
- [ ] **Bloc 21** : DX & CLI UX (25h)
- [ ] **Bloc 14** : TUI avancée (30h)
- [ ] **Bloc 17** : Performance (20h)

Voir `docs/suivi/backlog/README.md`.

---

## Priorité 4 — jamais (sauf raison forte)

Points identifiés mais **non pertinents** pour un projet
mono-utilisateur local.

- [ ] ❌ **Multi-utilisateurs** (bloc 28 dans backlog)
  - Hors scope, complexité énorme
- [ ] ❌ **100% coverage**
  - 80% suffit, effort marginal énorme
- [ ] ❌ **Dépendances lourdes** (Jinja2, transformers full, etc.)
  - Chaque dépendance est un coût
- [ ] ❌ **AI Safety / Ethics**
  - Bruit pour un projet perso
- [ ] ❌ **Analytics produit** (bloc 29)
  - Pas de télémétrie, pas de SaaS

---

## Règles de tri

Quand un nouveau point est identifié :

1. **Est-ce que c'est bloquant ?** → Priorité 1 ou hors liste
2. **Est-ce que ça améliore la robustesse ?** → Priorité 2
3. **Est-ce que ça améliore le confort ?** → Priorité 3
4. **Est-ce que c'est hors scope ?** → Priorité 4 ou poubelle

**Ne jamais** ajouter un point en Priorité 1 tant que la vague B
n'est pas terminée (sauf blocage réel).

---

## Historique

- **2026-10-14** : création du fichier. Capture les points
  discutés après la mise en place de la roadmap 3 vagues.
