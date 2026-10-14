# Bloc 8 — Chantier 1 : ProjectScanner

**Statut** : à démarrer
**Durée estimée** : 1h
**Dépendances** : aucune (démarrage du bloc 8)

---

## Objectif

Créer `core/indexer/scanner.py` : un wrapper au-dessus de
`FileScanner` (bloc 6) qui retourne une liste de fichiers enrichis
de métadonnées projet (extension, taille, lignes, langage).

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Réutilise `FileScanner` (pas de duplication) |
| 2 | Filtre par extension supportée (via `constants.py`) |
| 3 | Retourne une liste de `ScannedFile` (dataclass frozen) |
| 4 | Pas d'I/O de contenu (juste métadonnées) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/indexer/__init__.py`**

Exports :

- `ProjectScanner`
- `ScannedFile`

**`src/forgecode/core/indexer/scanner.py`**

Contenu :

- `ScannedFile` : dataclass frozen avec
  - `path: str` (relatif au root)
  - `extension: str`
  - `size_bytes: int`
  - `language: str | None`
- `ProjectScanner` :
  - `__init__(root: str)`
  - `scan() -> list[ScannedFile]`
  - filtre via `SUPPORTED_CODE_EXTENSIONS`
  - utilise `FileScanner` sous le capot

**`tests/core/indexer/test_scanner.py`**

Tests :

- scan d'un projet vide : liste vide
- scan d'un projet avec 2 fichiers `.py` : 2 résultats
- ignore les extensions non supportées
- ignore `.git`, `__pycache__`, etc. (hérité de `FileScanner`)
- language correctement détecté (`.py` → `python`)

### Fichiers à modifier

Aucun.

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/file_scanner.py`
2. `src/forgecode/core/constants.py`
3. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(indexer): add ProjectScanner wrapping FileScanner
```

---

## Critères de validation

- [ ] `scanner.py` créé
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
