# Bloc 7 — Chantier 1 : Embeddings locaux

**Statut** : à démarrer
**Durée estimée** : 2h30
**Dépendances** : aucune (démarrage du bloc 7)

---

## Objectif

Créer `memory/embeddings.py` : un wrapper autour de
`sentence-transformers` pour produire des embeddings locaux, avec
chargement lazy et fallback dégradé.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Dépendance `sentence-transformers` en extra `[memory]` |
| 2 | Modèle par défaut : `all-MiniLM-L6-v2` |
| 3 | Chargement lazy : le modèle n'est instancié qu'au premier appel |
| 4 | `EmbeddingManager` retourne une liste vide si dépendance absente |
| 5 | Batch encoding supporté (`encode_batch`) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/memory/embeddings.py`**

Contenu :

- `EmbeddingConfig` : dataclass avec
  - `model_name: str = "all-MiniLM-L6-v2"`
  - `device: str = "cpu"`
  - `normalize: bool = True`
- `EmbeddingManager` :
  - `__init__(config: EmbeddingConfig | None = None)`
  - `is_available() -> bool` : True si sentence-transformers importable
  - `encode(text: str) -> list[float]` : embedding unique
  - `encode_batch(texts: list[str]) -> list[list[float]]`
  - lazy loading interne
  - fallback : si dépendance absente, `is_available() == False`
    et `encode()` lève `RuntimeError` explicite

**`tests/memory/test_embeddings.py`**

Tests :

- `is_available()` renvoie False si sentence-transformers absent
- `encode()` lève `RuntimeError` si non disponible
- `encode()` sur texte simple (si dispo) : vecteur non vide
- `encode_batch()` retourne la bonne dimension
- deux textes similaires ont un produit scalaire élevé
- `EmbeddingConfig` par défaut = `all-MiniLM-L6-v2`

### Fichiers à modifier

**`pyproject.toml`**

- ajouter extra `[memory]` avec `sentence-transformers` + `chromadb`

---

## Fichiers dont j'ai besoin (inputs)

1. `pyproject.toml`
2. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(memory): add local EmbeddingManager with lazy loading
```

---

## Critères de validation

- [ ] `embeddings.py` créé
- [ ] Extra `[memory]` dans `pyproject.toml`
- [ ] Fallback dégradé si dépendance absente
- [ ] Tests passent (avec et sans dépendance)
- [ ] Pre-commit 7/7

---

## Journal

(vide)
