# Bloc 30 — Chantier 3 : Exemples de projets

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 4h
**Dépendances** : chantier 1

---

## Objectif

Créer 3 projets d'exemple prêts à l'emploi qui démontrent les
cas d'usage principaux de ForgeCode.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | 3 exemples : Python CLI, FastAPI minimal, refactor demo |
| 2 | Chaque exemple a son `README.md` |
| 3 | Chaque exemple est exécutable (`make demo` ou équivalent) |
| 4 | Chaque exemple a un `.forgecode/config.yaml` pré-rempli |
| 5 | Aucun exemple ne nécessite de modèle réel (tests mockés) |

---

## Livrables

### Fichiers à créer

**`examples/python-cli/`**

Contenu :

- `README.md` : objectif + commandes
- `src/hello.py` : petit programme Python
- `tests/test_hello.py`
- `.forgecode/config.yaml`

**`examples/fastapi-mini/`**

Contenu :

- `README.md`
- `app/main.py` : FastAPI minimal
- `tests/test_main.py`
- `.forgecode/config.yaml`

**`examples/refactor-demo/`**

Contenu :

- `README.md`
- `monolith.py` : fichier à refactorer (pattern guards)
- `.forgecode/config.yaml`

**`examples/README.md`**

Index des exemples + commandes rapides.

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/benchmarks/agentic/tasks/` (inspiration)
2. `README.md` (racine)

---

## Commit cible

```
docs(examples): add 3 example projects
```

---

## Critères de validation

- [ ] 3 exemples créés
- [ ] Chaque exemple est exécutable
- [ ] Chaque exemple a un README
- [ ] Index global cohérent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
