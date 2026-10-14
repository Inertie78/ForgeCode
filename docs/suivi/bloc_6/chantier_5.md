# Bloc 6 — Chantier 5 : SBERTRanker

**Statut** : à démarrer (après chantier 4)
**Durée estimée** : 3h30
**Dépendances** : chantier 2

---

## Objectif

Ajouter une stratégie de ranking sémantique basée sur SBERT
(sentence-transformers). Utilise un modèle local léger.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Dépendance `sentence-transformers` en extra `[semantic]` |
| 2 | Modèle par défaut : `all-MiniLM-L6-v2` (rapide, ~80 Mo) |
| 3 | Chargement lazy : le modèle n'est instancié qu'au premier appel |
| 4 | Encodage : embeddings fichier (premier chunk) vs query, cosine |
| 5 | Fallback : si SBERT absent, warning + retour liste vide |
| 6 | Le ranker NE reconstruit PAS l'index à chaque appel (cache local) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/context/ranking/sbert.py`**

Contenu :

- `SBERTConfig` : dataclass avec `model_name`, `cache_size`
- `SBERTRanker` : implémente `FileRanker`
  - chargement lazy du modèle
  - encodage de la query
  - encodage des premiers N caractères de chaque fichier
    (fallback : nom)
  - similarité cosinus
  - tri décroissant
- `ImportError` propre si `sentence-transformers` manquant

**`tests/core/test_context_ranking_sbert.py`**

Tests :

- SBERT non installé : `ImportError` clair
- SBERT installé : scores retournés cohérents (petit corpus)
- robustesse sur query vide
- fallback si fichier illisible

### Fichiers à modifier

**`src/forgecode/core/context/ranking/__init__.py`**

- exporter `SBERTRanker`, `SBERTConfig`

**`pyproject.toml`**

- ajouter extra `[semantic]` avec `sentence-transformers`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/ranking/base.py`
2. `src/forgecode/core/context/file_reader.py`
3. `pyproject.toml`

---

## Commit cible

```
feat(context): add SBERTRanker with sentence-transformers
```

---

## Critères de validation

- [ ] `ranking/sbert.py` créé
- [ ] Extra `[semantic]` dans `pyproject.toml`
- [ ] ImportError clair si dépendance manquante
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
