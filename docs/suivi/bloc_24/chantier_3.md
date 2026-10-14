# Bloc 24 — Chantier 3 : Build + doc installation

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 2h30
**Dépendances** : chantiers 1, 2

---

## Objectif

Vérifier que le build wheel + sdist fonctionne, produire
`docs/INSTALL.md`, clore le bloc 24.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Build via `python -m build` |
| 2 | Vérification dans un venv propre |
| 3 | Wheel + sdist dans `dist/` |
| 4 | `docs/INSTALL.md` : 3 méthodes (pip, pipx, source) |
| 5 | Publication PyPI non traitée (bloc futur optionnel) |

---

## Livrables

### Fichiers à créer

**`docs/INSTALL.md`**

Sections :

1. Prérequis (Python 3.12+)
2. Installation rapide : `pip install forgecode`
3. Installation avec extras : `pip install "forgecode[all]"`
4. Installation depuis les sources : `pip install -e .`
5. Installation isolée : `pipx install forgecode`
6. Vérification : `forgecode version`
7. Désinstallation
8. Troubleshooting

### Fichiers à modifier

**`docs/ROADMAP.md`**

- passer bloc 24 en terminé

**`docs/suivi/bloc_24/README.md`**

- passer bloc en terminé

---

## Fichiers dont j'ai besoin (inputs)

1. `pyproject.toml`
2. `CHANGELOG.md`
3. `src/forgecode/cli/app.py`
4. `docs/ROADMAP.md`

---

## Commit cible

```
docs(packaging): add INSTALL.md and verify build, close bloc 24
```

---

## Critères de validation

- [ ] `python -m build` produit wheel + sdist
- [ ] Installation dans un venv propre OK
- [ ] `forgecode version` fonctionne après installation
- [ ] `docs/INSTALL.md` complet
- [ ] `docs/ROADMAP.md` mis à jour
- [ ] Pre-commit 7/7

---

## Journal

(vide)
