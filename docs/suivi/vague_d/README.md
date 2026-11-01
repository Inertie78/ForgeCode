# Vague D — Autonomie de haut niveau

**Statut** : à démarrer (après Vague B)
**Objectif** : transformer ForgeCode en agent autonome capable de
décomposer, exécuter et évaluer des objectifs de haut niveau.
**Durée estimée** : ~80h (4 blocs)
**Dépendances** : Vague A (prompt system, indexer), Vague B (base stable)

---

## Contexte

ForgeCode aujourd'hui :
- ✅ Lit et comprend un projet (bloc 8 : indexer)
- ✅ Exécute un plan **fourni** par un humain (orchestrateur bloc 4)
- ✅ Modifie du code (tools bloc 5)
- ❌ **Ne décide pas** de ce qu'il faut faire
- ❌ **N'évalue pas** si le résultat correspond à l'intention
- ❌ **N'itère pas** seul en cas d'échec

La Vague D comble ces 3 manques.

---

## Les 4 blocs

| # | Bloc | Livrable | Dépend de |
|---|------|----------|-----------|
| 31 | Planificateur autonome | `core/planning/autonomous_planner.py` | bloc 9 (Prompt System) + bloc 8 (indexer) |
| 32 | Évaluateur sémantique | `core/planning/semantic_evaluator.py` | bloc 31 + reviewer bloc 4 |
| 33 | Mémoire procédurale | `core/memory/procedural.py` | bloc 7 (ChromaDB) + bloc 31 |
| 34 | Boucle agent complète | `core/agent/autonomous_loop.py` | blocs 31, 32, 33 |

Ordre validé : **31 → 32 → 33 → 34**.

---

## Contraintes

- Rétrocompatibilité stricte (l'orchestrateur actuel reste utilisable)
- Pre-commit 8/8 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique
- **Pas de self-modification** tant que le bloc 28 n'est pas activé

---

## Critère de succès

Un humain formule « ajoute une commande `forge export --format html` »
et ForgeCode :
1. Décompose en tâches (créer `export.py`, l'enregistrer dans `app.py`, ajouter des tests)
2. Exécute le plan
3. Évalue : les tests passent **et** l'exemple concret fonctionne
4. Si échec : révise le plan et réessaie (max K fois)
5. Si succès : commit propre, ou demande de validation humaine

**Sans intervention humaine** entre l'étape 1 et l'étape 5.

---

## Journal

Voir `journal.md` (à créer au démarrage).
