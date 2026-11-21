# Bloc 30 — Polish / Productization

**Statut** : ✅ terminé
**Objectif** : transformer ForgeCode en produit utilisable sans friction
**Durée estimée** : 15h (4 chantiers)
**Dépendances** : blocs 1–24

---

## Contexte

ForgeCode est installable (bloc 24) et testé (bloc 15). Il manque
l'expérience produit :

- première utilisation guidée (`forgecode init`)
- exemples concrets (projets, workflows)
- documentation utilisateur (non développeur)
- parcours CLI différenciés (débutant / avancé / autonome)

Ce bloc est le dernier de la vague B. Il transforme le produit
technique en produit utilisable.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | `forgecode init` : wizard minimal (5 étapes max) | Éviter la fatigue utilisateur |
| 2 | Templates : 3 projets d'exemple (Python CLI, FastAPI, refactor) | Couvre 80% des cas |
| 3 | Docs : `docs/USER_GUIDE.md` (français) + `docs/QUICKSTART.md` | Accessible |
| 4 | Pas de TUI dans ce bloc (voir bloc 14 optionnel) | Hors scope |
| 5 | Pas de télémétrie par défaut | Respect vie privée |
| 6 | Config par défaut sensée, zéro config obligatoire | DX |

---

## Architecture cible

```
src/forgecode/cli/commands/
├── init.py              # NOUVEAU : forgecode init
├── doctor.py            # NOUVEAU : forgecode doctor
└── ...                  # existant

examples/
├── python-cli/          # NOUVEAU
├── fastapi-mini/        # NOUVEAU
└── refactor-demo/       # NOUVEAU

docs/
├── USER_GUIDE.md        # NOUVEAU
├── QUICKSTART.md        # NOUVEAU
└── FAQ.md               # NOUVEAU
```

---

## Les 4 chantiers

|---|----------|-----------|-------|
| # | Chantier | Livrables | Durée | Statut |
|---|----------|-----------|-------|--------|
| 1 | Wizard `forgecode init` | `cli/commands/init.py`, templates | 4h | ✅ |
| 2 | Diagnostic `forgecode doctor` | `cli/commands/doctor.py` | 3h | ✅ |
| 3 | Exemples de projets | `examples/` | 4h | ✅ |
| 4 | Docs utilisateur | `docs/USER_GUIDE.md`, `QUICKSTART.md`, `FAQ.md` | 4h | ✅ |

Ordre validé : 1 → 2 → 3 → 4.

---

## Contraintes

- Rétrocompatibilité stricte
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique
- Wizard < 5 étapes
- Aucune télémétrie activée par défaut

---

## Journal

Voir `journal.md`.
