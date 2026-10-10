# Étapes extra — Vision long terme

**Document directionnel** — ne pas traiter comme une spécification.

Ce document capture les **intentions** pour les phases au-delà de la Phase 5.
Il est volontairement **haut niveau** : les détails d'implémentation seront
redéfinis au moment de l'attaque, car l'architecture aura évolué entre-temps.

**Statut** : 📝 Planifié — à attaquer **après** :
1. La stabilisation complète de la Phase 5 (orchestrateur, benchmark, agents)
2. L'implémentation des **mémoires** (contexte persistant entre sessions)
3. La résolution des dettes #20, #21 (nettoyage, reviewer write_file)

**Dernière mise à jour** : 2026-10-04 (session pyright + dette #19).

---

## Contexte

ForgeCode est aujourd'hui capable de :

- Recevoir un workspace **mono-fichier** (`solution.py`)
- Générer un plan (`planner`), l'exécuter (`executor`)
- Déclencher automatiquement `architect` (>8 steps), `analysis` (ambigu),
  `debugger` (échec test), `reviewer` (après edit)
- Valider par **tests externes** (`sandbox.py` → pytest)

Ce qui **manque** pour tenir la promesse d'un « Claude Code maison » :

- **Multi-fichiers réel** : le LLM ne peut pas créer/split/refactoriser
  en plusieurs fichiers dans le benchmark
- **Validation qualité** : `pylint` et `xenon` ne sont **pas** intégrés
  à l'orchestrateur
- **Boucle qualité** : le reviewer valide le **patch**, pas la **qualité
  globale** du code produit
- **Benchmark qualité** : aucun test ne valide que ForgeCode améliore
  réellement la qualité (lint, complexité) d'un projet

---

## Étape 3 — Phase B — Refactoring + qualité

**Statut** : ✅ **Terminée le 2026-10-10** (8 paliers, 8 commits)

**Palier** | **Commit** | **Livrable**
---|---|---|
P1 | `8586bb1` | Tool `run_pylint` (JSON structuré)
P2 | `6a8cd31` | Tool `run_xenon` (radon cc --json)
P3 | `c9e872f` | `QualityGateConfig` (3 modes)
P4 | `afa3bd1` | Quality gate + intégration pipeline patch
P5 | `fb3eaa6` | Tâche `refactor_split` (monolithe → 3 fichiers)
P6 | `8ffc1be` | Dimension qualité dans le scorer (25% opt-in)
P7 | `57b77cb` | Rapport enrichi (alertes 🔴🟡 + colonnes)
P8 | (à committer) | Documentation + dette #22

**Résultat** : pylint 10.00/10 · pyright 0 · 2459 tests (+43 vs v0.7.4)

**Voir** : `docs/QUALITY.md` pour le guide complet.

**Reste hors Phase B** :
- Bench manuel `refactor_split` avec 2-3 modèles
- Mémoires persistantes (Étape 4)
- Split des fichiers > 500 lignes

### 3.1 — Diagnostic préalable (Étape 2, à faire AVANT)

Avant d'attaquer la Phase B, il faut **savoir** ce qui fonctionne déjà
et ce qui casse. C'est un **pré-requis** non négociable.

**Actions de diagnostic** :

1. **Lancer un bench `architect_complex` multi-fichiers** avec une tâche
   qui force le LLM à créer/modifier plusieurs fichiers.
2. **Observer** :
   - Le LLM peut-il créer **de nouveaux fichiers** ? (via `write_file`)
   - Le patch pipeline sait-il écrire dans **N fichiers** simultanément ?
   - Le sandbox copie-t-il **tous** les `.py` du workspace dans le tmpdir ?
   - `find_solution_in_workspace` trouve-t-il la classe finale si elle est
     dans un **nouveau fichier** (`parser.py`) au lieu de `solution.py` ?
   - Le scorer agrège-t-il **plusieurs fichiers** ou reçoit-il **une string** ?
3. **Lister les manques** dans `docs/BUGS.md` (nouvelle section dédiée).

**Résultat du diagnostic** : une liste de **blocages concrets** à lever
avant la Phase B. Sans ce diagnostic, on construit dans le vide.

### 3.2 — Tools `run_pylint` + `run_xenon`

**Intention** : ajouter deux tools à l'orchestrateur pour mesurer la
qualité du code produit.

**Comportement attendu** :

- `run_pylint(path)` → exécute pylint sur un fichier ou dossier,
  retourne un `ToolResult` avec :
  - `score` : float (0-10)
  - `messages` : liste structurée
  - `errors` : liste des erreurs bloquantes
- `run_xenon(path)` → exécute xenon avec les seuils du projet,
  retourne un `ToolResult` avec :
  - `max_rank` : rang le plus élevé détecté (A-F)
  - `blocks_above_b` : liste des blocs > B
  - `passed` : booléen

**Intégration** : tools accessibles au **reviewer** et au **planner**
(le planner peut décider de lancer pylint avant de valider son plan).

**Points ouverts** (à trancher au moment de l'implémentation) :

- Faut-il un tool par outil, ou un tool `run_quality_checks` qui fait les deux ?
- Comment gérer les seuils ? (config, hardcodé, par projet)
- Faut-il mettre en cache les résultats par hash de fichier ?

### 3.3 — Reviewer enrichi

**Intention** : le reviewer ne valide plus seulement le **patch**,
mais la **qualité globale** du code après patch.

**Comportement attendu** :

Le reviewer, après avoir validé le patch, lance :
1. `run_pylint` → exige `score >= 10.0` (ou seuil configurable)
2. `run_xenon` → exige `max_rank <= B`
3. `run_tests` → exige `passed == True`

Si l'un échoue, il **rejette** le patch avec un motif précis :

```
REJECTED: pylint score 9.8 (seuil 10.0)
- too-many-locals: foo.py:42
- missing-docstring: bar.py:12
```

**Conséquence** : le plan **retry** avec un patch correctif → boucle qualité.

**Points ouverts** :

- Faut-il un mode « warn » (non bloquant) et un mode « strict » (bloquant) ?
- Comment gérer les exceptions acceptées (`docs/QUALITY.md`) ?
- Que faire si le LLM n'arrive pas à atteindre 10/10 après N retries ?

### 3.4 — Mémoires (pré-requis à l'Étape 3)

**Statut** : ⏸️ À faire **avant** l'Étape 3.

**Intention** : permettre à ForgeCode de **mémoriser** :

- Les décisions d'architecture prises entre sessions
- Les exceptions qualité acceptées (lien avec `docs/QUALITY.md`)
- Les préférences de l'utilisateur (seuils, conventions)

**Raison** : sans mémoire, le reviewer ne peut pas **savoir** qu'une
exception a été acceptée → il rejettera des patchs légitimes.

**Effort** : à estimer en session dédiée.

### 3.5 — Nouvelle dette : #22

À documenter dans `docs/BUGS.md` :

> **#22 — Multi-fichiers complet avec validation qualité**
>
> Description : le benchmark et l'orchestrateur ne savent pas encore
> gérer un projet multi-fichiers avec validation pylint/xenon.
>
> Effort : 2-3 sessions.
>
> Pré-requis : mémoires, diagnostic Étape 2.

---

## Étape 4 — Benchmark qualité

**Statut** : ⏸️ En attente (après Étape 3)

**Objectif** : mesurer objectivement **l'apport de ForgeCode** en termes
de qualité de code, pas seulement de tests verts.

**Effort estimé** : 1 session.

### 4.1 — Nouvelle dimension de scoring

**Intention** : enrichir le scorer du benchmark agentique avec une
**dimension qualité**.

**Score actuel** :
- 40% tests externes
- 30% tests générés
- 20% naming
- 10% divers

**Score enrichi** (proposition) :
- 30% tests externes
- 20% tests générés
- 15% naming
- **25% qualité** (pylint + xenon + absence de régression)
- 10% divers

**Points ouverts** :

- Comment mesurer la **régression** ? (avant/après pylint/xenon)
- Faut-il **pénaliser** les patchs qui dégradent la qualité ?
- Comment gérer les projets sans pylint configuré ?

### 4.2 — Nouvelle tâche `refactor_split`

**Intention** : une tâche qui force le LLM à **décomposer** un module
en plusieurs fichiers, **sans dégrader** la qualité.

**Description** :

> Un fichier `monolith.py` contient 3 classes et 5 fonctions
> indépendantes. Décompose-le en `models.py`, `utils.py`, et
> `main.py` en respectant les dépendances. Chaque fichier doit
> passer pylint ≥ 10 et xenon ≤ B. Les tests externes existants
> doivent continuer à passer.

**Critères objectifs** :

- `pylint monolith.py` → N/A (fichier supprimé)
- `pylint models.py utils.py main.py` → ≥ 10/10 chacun
- `xenon --max-absolute B` → 0 bloc hors seuil
- Tests externes → 100% passed
- Aucun import cassé

**Valeur ajoutée** : cette tâche teste **la vraie promesse** de
ForgeCode — un assistant qui **améliore** la qualité, pas juste
qui **fait passer** des tests.

### 4.3 — Rapport enrichi

**Intention** : le rapport de benchmark doit afficher :

- `agents_used` (déjà présent)
- `quality_before` / `quality_after` (pylint, xenon)
- `quality_delta` (amélioration/dégradation)
- `files_created` / `files_modified` / `files_deleted`

**Objectif** : permettre de **comparer** plusieurs modèles LLM sur leur
capacité à **maintenir/améliorer** la qualité.

### 4.4 — Alertes qualité

**Intention** : ajouter des alertes automatiques dans le rapport :

- 🔴 Régression qualité détectée (pylint baisse)
- 🟡 Complexité introduite (nouveau bloc > B)
- 🟢 Amélioration qualité (pylint monte)

Cohérent avec les alertes existantes (`_alert_debugger_used`).

---

## Ce qui viendra **après** l'Étape 4

À titre indicatif (pas engageant) :

- **Phase C — Mémoires persistantes** : contexte entre sessions,
  apprentissage des préférences utilisateur
- **Phase D — Plugins** : architecture pour étendre ForgeCode
- **Phase E — Packaging PyPI** : distribution officielle
- **Phase F — Multi-utilisateurs** : sessions partagées, collaboration

---

## Ordre d'attaque recommandé

```
1. [MAINTENANT] Phase A — multi-fichiers minimal (30 min)
   → Débloque #19, commit dédié

2. [PROCHAINEMENT] Stabilisation Phase 5
   → Résoudre #20, #21
   → Boucle qualité sur les tâches existantes

3. [APRÈS] Mémoires
   → Contexte persistant entre sessions
   → Pré-requis à l'Étape 3

4. [ENSUITE] Étape 2 — Diagnostic multi-fichiers
   → Liste les blocages concrets
   → Documente dans BUGS.md

5. [ENSUITE] Étape 3 — Phase B
   → Tools lint/xenon
   → Reviewer enrichi
   → Boucle qualité

6. [ENFIN] Étape 4 — Benchmark qualité
   → Scoring qualité
   → Tâche refactor_split
   → Rapport enrichi
```

**Règle d'or** : ne **pas** sauter d'étape. Chaque phase **débloque** la suivante.

---

## Notes pour la session future

Quand tu attaqueras ce document :

1. **Lis d'abord** `docs/BUGS.md` et `docs/DIAGNOSTIC_ORCH.md` (état actuel)
2. **Vérifie** que les pré-requis sont bien faits (mémoires, stabilisation)
3. **Actualise** ce document : l'architecture aura évolué
4. **Ne pas** implémenter directement ce document — il est **directionnel**
5. **Créer** une dette ciblée dans `BUGS.md` pour chaque étape attaquée

---

## Historique

- **2026-10-04** : création initiale. Vision long terme après Phase 5.
  Bloqué par : stabilisation Phase 5, mémoires, résolution dettes #20-#21.
