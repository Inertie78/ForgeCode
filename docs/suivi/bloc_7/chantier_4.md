# Bloc 7 — Chantier 4 : Intégration MemoryManager + CLI

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 3h
**Dépendances** : chantiers 0 à 3

---

## Objectif

Brancher la mémoire long-terme dans `MemoryManager` sans casser la
rétrocompatibilité, et livrer le CLI `forge memory` sans lequel la
mémoire est une boîte noire inutilisable.

**Pourquoi le CLI est obligatoire et pas un bonus** : sans
`forge memory stats/search/prune/clear`, l'utilisateur ne peut ni
inspecter ce qui est mémorisé, ni purger, ni vérifier que ça marche.
Il désactive la mémoire par méfiance. Le CLI est la condition de
viabilité du bloc 7.

---

## Décisions actées

| # | Décision |
|---|----------|
| D-MGR-1 | `MemoryManager()` sans argument = comportement actuel strict (court-terme seul). Zéro régression sur les 2906 tests. |
| D-MGR-2 | `MemoryManager(config: MemoryConfig \| None = None)` : si config absente ou deps absentes → long-terme `None`, WARNING unique (pas à chaque appel). |
| D-MGR-3 | `retriever` injectable (L1) : les tests injectent un fake, pas de Chroma ni de modèle. |
| D-MGR-4 | `remember_long_term(text, metadata) -> str \| None` : `None` = long-terme indisponible, WARNING loggé. Pas de faux id. |
| D-MGR-5 | `long_term` est une **property**, pas un attribut mutable. On ne remplace pas le retriever après construction. |
| D-MGR-6 | `MemoryConfig` reste dans `memory/config.py` (L5). **Pas** dans `core/config.py`. `Settings` Pydantic ne la connaît pas. |
| D-MGR-7 | CLI `forge memory` : sous-commandes `stats`, `search`, `prune`, `clear`, `download-model`. |
| D-MGR-8 | `prune` explicite (`--keep-last N` ou `--older-than D`), pas de purge automatique. `clear` demande `--yes`. |
| D-MGR-9 | `__init__.py` exporte explicitement via `__all__` : `MemoryManager`, `MemoryConfig`, `ShortTermMemory`, `SentenceEmbedder`, `VectorStore`, `MemoryRetriever`, `SearchHit`. Pas de wildcard implicite. |

---

## Livrables

### Fichiers modifiés

- **`src/forgecode/memory/manager.py`**
  - `__init__(config=None, *, short_term=None, retriever=None)`
  - `property long_term -> MemoryRetriever | None`
  - `async remember_long_term(text, metadata) -> str | None`
  - `get_memory()` inchangé (rétrocompat)

- **`src/forgecode/memory/__init__.py`**
  - `__all__` explicite (voir D-MGR-9)
  - imports depuis `manager`, `short_term`, `config`, `retrieval`,
    `vector_store`, `core.embedding`

- **`src/forgecode/cli/app.py`**
  - enregistrement du groupe `memory` (`forge memory ...`)

### Fichiers créés

- **`src/forgecode/cli/memory.py`** (~150 LOC)
  - commandes `stats`, `search`, `prune`, `clear`, `download-model`
  - `download-model` : pré-télécharge le modèle SBERT pour usage
    offline (`HF_HUB_OFFLINE=1`)

- **`tests/memory/test_manager.py`** (~7 tests)
  - `MemoryManager()` par défaut : `long_term is None` (rétrocompat)
  - `MemoryManager(config=MemoryConfig())` avec fake retriever :
    `long_term` non-None
  - `MemoryManager(config=MemoryConfig())` sans deps :
    `long_term is None`, WARNING une seule fois
  - `remember_long_term` retourne un id avec retriever
  - `remember_long_term` retourne `None` sans retriever
  - `get_memory()` signature inchangée
  - `long_term` est une property (pas mutable)

- **`tests/cli/test_memory.py`** (~4 tests)
  - `stats` affiche les compteurs
  - `search` retourne des résultats
  - `prune --keep-last` respecte la limite
  - `clear --yes` vide

### Fichiers à ne pas créer maintenant

- **`docs/MEMORY.md`** : livré à la **fin du bloc 7** (lecture C).

---

## Critères de validation

- [ ] `MemoryManager()` (sans arg) : 0 régression sur les 2906
- [ ] `MemoryManager(config=...)` : long-terme conditionnel
- [ ] `remember_long_term` retourne `str | None`, jamais de faux id
- [ ] CLI `forge memory` fonctionnel (5 sous-commandes)
- [ ] `prune` / `clear` explicites, pas d'automatique
- [ ] `__all__` explicite dans `memory/__init__.py`
- [ ] Tests verts (11 nouveaux)
- [ ] Pre-commit 8/8

---

## Commit

```
feat(memory): wire MemoryManager + CLI forge memory
```

---

## Journal

À remplir : décisions D-MGR-1 à 9, choix CLI (typer), métriques.
