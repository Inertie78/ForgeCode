# Bloc 7 — Chantier 2 : Vector store (ChromaDB)

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 2h30
**Dépendances** : chantier 1 (dim du modèle), chantier 0 (config)

---

## Objectif

Créer `memory/vector_store.py` : un wrapper persistant autour de
ChromaDB pour stocker et rechercher des vecteurs par similarité.

---

## Décisions actées

| # | Décision |
|---|----------|
| D-VS-1 | `VectorStore` **réutilise `MemoryConfig`**, pas de `VectorStoreConfig` séparée. Une seule source de vérité pour `path`, `collection`. |
| D-VS-2 | `client_factory` injectable (L1). Les tests n'utilisent **pas** ChromaDB (fake dict en mémoire). Un seul test d'intégration `@pytest.mark.integration`, exclu par défaut. |
| D-VS-3 | `SearchHit.distance` (ce que Chroma retourne) + `property similarity = 1 - distance`. Pas de `score` ambigu. |
| D-VS-4 | `vector: np.ndarray`, pas `list[float]`. On reste en numpy. |
| D-VS-5 | `get(id)` ajouté : le CLI `forge memory search` en a besoin. |
| D-VS-6 | `is_available()` → `find_spec("chromadb")`, ne charge rien. |
| D-VS-7 | Pas de fallback no-op silencieux. `add`/`search`/etc. lèvent `RuntimeError` explicite si Chroma absent. La résilience vit dans `MemoryManager` (chantier 4). |
| D-VS-8 | Extra `[vector]` créé (chromadb seul). `sentence-transformers` reste dans `[semantic]`. |
| D-VS-9 | `clear()` supprime et recrée la collection (pas de `delete(where={})` fragile). |

---

## Livrables

### Fichiers créés

- **`src/forgecode/memory/vector_store.py`** (~180 LOC)
  - `SearchHit` (frozen dataclass) : `id`, `distance`, `metadata`,
    `property similarity`
  - `VectorStore` : `__init__(config, *, client_factory=None)`,
    `is_available()`, `add(id, vector, metadata)`,
    `add_batch(items)`, `search(vector, top_k)`, `get(id)`,
    `delete(id)`, `count()`, `clear()`

- **`tests/memory/test_vector_store.py`** (~10 tests unitaires avec
  fake client + 1 test intégration marqué)
  - `is_available()` suit `find_spec`
  - `add` + `search` retourne le bon élément
  - `search(top_k)` respecté
  - `search` sur store vide → `[]`
  - `get` retourne `None` si absent
  - `delete` retire
  - `count` cohérent
  - `clear` vide
  - `similarity` = `1 - distance`
  - `@pytest.mark.integration` : persistence réelle Chroma

### Fichiers modifiés

- **`pyproject.toml`** — ajout extra `[vector] = ["chromadb>=0.5"]` +
  `markers = ["integration: ..."]` dans `[tool.pytest.ini_options]`
  + `addopts = "-m 'not integration'"` par défaut

---

## Signature

```python
@dataclass(frozen=True)
class SearchHit:
    id: str
    distance: float
    metadata: dict[str, Any]

    @property
    def similarity(self) -> float:
        return 1.0 - self.distance


class VectorStore:
    def __init__(
        self,
        config: MemoryConfig | None = None,
        *,
        client_factory: Callable[[Path], Any] | None = None,
    ) -> None: ...

    def is_available(self) -> bool: ...
    def add(self, id: str, vector: np.ndarray, metadata: dict) -> None: ...
    def add_batch(self, items: list[tuple[str, np.ndarray, dict]]) -> None: ...
    def search(self, vector: np.ndarray, top_k: int = 5) -> list[SearchHit]: ...
    def get(self, id: str) -> SearchHit | None: ...
    def delete(self, id: str) -> None: ...
    def count(self) -> int: ...
    def clear(self) -> None: ...
```

---

## Critères de validation

- [ ] `vector_store.py` créé, réutilise `MemoryConfig`
- [ ] Tests unitaires avec fake client (sans Chroma)
- [ ] Test d'intégration marqué `@pytest.mark.integration`
- [ ] `SearchHit.distance` + `similarity` corrects
- [ ] `RuntimeError` explicite si Chroma absent
- [ ] Persistence vérifiée (test intégration)
- [ ] Extra `[vector]` dans `pyproject.toml`
- [ ] Pre-commit 8/8

---

## Commit

```
feat(memory): VectorStore (ChromaDB, persistent, injectable client)
```

---

## Journal

À remplir : décisions D-VS-1 à 9, choix du fake client, résultat
test intégration, métriques.
