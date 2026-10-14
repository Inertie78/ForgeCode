# Bloc 30 — Chantier 4 : Docs utilisateur + clôture

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 4h
**Dépendances** : chantiers 1, 2, 3

---

## Objectif

Produire la documentation utilisateur finale, clore le bloc 30 et
terminer la vague B.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `USER_GUIDE.md` en français | Cohérent avec ton usage |
| 2 | `QUICKSTART.md` en 5 minutes | Première victoire rapide |
| 3 | `FAQ.md` : 10 questions fréquentes | Couvre les blocages |
| 4 | `docs/ROADMAP.md` mis à jour (vague B terminée) |
| 5 | Un mot sur la vague C (backlog) dans le README |

---

## Livrables

### Fichiers à créer

**`docs/QUICKSTART.md`**

- 5 minutes, 3 commandes : `pip install`, `forgecode init`, `forgecode chat`
- Une capture d'écran textuelle (ascii) si possible

**`docs/USER_GUIDE.md`**

Sections :

1. Installation
2. Configuration (`forgecode init`)
3. Chat interactif
4. Mode autonome
5. Slash commands
6. Fichiers et workspace
7. Modèles LLM supportés
8. Bonnes pratiques
9. Troubleshooting

**`docs/FAQ.md`**

10 questions :

- Ça marche sans GPU ?
- Faut-il Ollama ?
- Comment ajouter un modèle ?
- Où sont stockés les logs ?
- Comment activer la mémoire long-terme ?
- Comment utiliser SBERT ?
- Comment contribuer ?
- Comment lancer les tests ?
- Comment packager ?
- Quel est le roadmap ?

### Fichiers à modifier

**`README.md`** (racine)

- lien vers `docs/QUICKSTART.md`
- lien vers `docs/USER_GUIDE.md`
- mention des exemples

**`docs/ROADMAP.md`**

- passer bloc 30 en terminé
- marquer la vague B comme complète
- reclasser la vague C (backlog)

**`docs/suivi/bloc_30/README.md`**

- passer bloc en terminé

---

## Fichiers dont j'ai besoin (inputs)

1. `docs/INSTALL.md`
2. `docs/TESTING.md`
3. `docs/CONTEXT.md`
4. `docs/MEMORY.md`
5. `docs/INDEXER.md`
6. `docs/PROMPTS.md`
7. `docs/SANDBOX.md`
8. `README.md`
9. `docs/ROADMAP.md`

---

## Commit cible

```
docs(product): add QUICKSTART, USER_GUIDE, FAQ, close bloc 30
```

---

## Critères de validation

- [ ] `QUICKSTART.md`, `USER_GUIDE.md`, `FAQ.md` créés
- [ ] `README.md` mis à jour
- [ ] `docs/ROADMAP.md` mis à jour
- [ ] Vague B marquée complète
- [ ] Pre-commit 7/7

---

## Journal

(vide)
