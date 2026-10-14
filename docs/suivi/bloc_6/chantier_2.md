# Bloc 6 — Chantier 2 : Abstraction FileRanker

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 3h
**Dépendances** : chantier 1

---

## Objectif

Créer l'abstraction `FileRanker` (Protocol) qui servira de contrat
commun à tous les rankers (lexical, bm25, sbert, hybrid).

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `FileRanker` = Protocol (pas ABC) |
| 2 | Interface sync par défaut (compatible async par composition) |
| 3 | Signature : `rank(files, root, query) -> list[tuple[str, float]]` |
| 4 | Le résultat est trié par score décroissant |
| 5 | Les fichiers avec score ≤ 0 sont exclus |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/context/ranking/__init__.py`**

Exports :

- `FileRanker`
- (les rankers concrets seront ajoutés dans les chantiers suivants)

**`src/forgecode/core/context/ranking/base.py`**

Contenu :

- `FileRanker` : Protocol avec méthode `rank(files, root, query)`
- docstring expliquant le contrat :
  - entrée : liste de chemins relatifs, racine, query utilisateur
  - sortie : liste de tuples `(path, score)` triée décroissante
  - les fichiers avec score ≤ 0 sont exclus

**`tests/core/test_context_ranking_base.py`**

Tests :

- vérifier que `FileRanker` est un Protocol utilisable
- vérifier qu'une classe conforme satisfait le Protocol
- vérifier qu'une classe non conforme ne satisfait pas le Protocol

### Fichiers à modifier

Aucun.

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/file_scorer.py` (référence pour la signature)
2. `src/forgecode/core/context/__init__.py`

---

## Commit cible

```
feat(context): add FileRanker Protocol
```

---

## Critères de validation

- [ ] `ranking/base.py` créé
- [ ] `FileRanker` est un Protocol
- [ ] Tests passent
- [ ] Pylint 10/10, Pyright 0, Xenon 0 bloc C
- [ ] Pre-commit 7/7

---

## Journal

(vide)
