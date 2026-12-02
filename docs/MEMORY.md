# Memory — Mémoire long-terme

Mémoire long-terme de ForgeCode — stockage, recherche sémantique, CLI.

**Statut** : implémenté (Bloc 7, terminé).
**Auteur** : inertie.
**Dernière mise à jour** : 2026-10-19.
**Périmètre** : `src/forgecode/memory/`, `src/forgecode/cli/commands/memory.py`,
`src/forgecode/core/embedding.py`.

---

## À quoi ça sert

ForgeCode peut mémoriser du texte (notes, préférences, faits,
fragments de contexte) entre deux sessions, et le retrouver par
**recherche sémantique** — pas par mots-clés exacts.

Cas d'usage typiques :

- « Retiens que l'utilisateur préfère le thé au café. »
- « Retiens que le projet X utilise pytest + pylint 10/10. »
- « Qu'est-ce que je t'avais dit sur mes préférences de boisson ? »

La mémoire long-terme est **optionnelle** : ForgeCode fonctionne sans,
et sans elle `MemoryManager` se comporte exactement comme au bloc 4
(mémoire court-terme seule).

**Deux modes d'utilisation** :

1. **Programmatique** — `MemoryManager.remember_long_term()` et
   `retriever.search()`.
2. **CLI** — `forge memory stats|search|prune|clear|download-model`.

---

## Installation

La mémoire long-terme a deux dépendances optionnelles :

```bash
# Embedder (calcul des vecteurs) — sentence-transformers
pip install -e ".[semantic]"

# Store (persistance) — chromadb
pip install -e ".[vector]"

# Les deux (recommandé)
pip install -e ".[semantic,vector]"
```

Sans l'une des deux, la mémoire long-terme est **désactivée** :
`MemoryManager.long_term` est `None`, `remember_long_term()` retourne
`None` et un WARNING unique est loggé au démarrage.

Pour pré-télécharger le modèle d'embedding (utile en offline) :

```bash
forge memory download-model
```

Le modèle (`all-MiniLM-L6-v2`, ~90 MB) est mis en cache Hugging Face.
Après ça, `HF_HUB_OFFLINE=1` fonctionne.

---

## CLI `forge memory`

Cinq sous-commandes. Toutes construisent leur propre `MemoryConfig`
(défauts XDG), donc pas de flag de config à passer.

### `stats` — compteurs

```bash
$ forge memory stats
Long-term memory available: yes
Documents stored         : 42
```

### `search` — recherche sémantique top-k

```bash
$ forge memory search "préférences de boisson" --top-k 3
Top 3 result(s):
 1. a1b2c3...  sim=+0.847  [kind=preference, agent=alice]
 2. d4e5f6...  sim=+0.612  [kind=note]
 3. g7h8i9...  sim=+0.503
```

- `--top-k` / `-k` : nombre de résultats (défaut 5).
- La similarité affichée est `1 - distance` (cosinus), dans `[-1, 1]`.
  `+1` = identique, `0` = orthogonal, `-1` = opposé.

### `prune` — suppression ciblée

```bash
# Garde les 20 entrées les plus récentes (tri par created_at)
forge memory prune --keep-last 20

# Supprime les entrées créées il y a plus de 30 jours
forge memory prune --older-than 30
```

**Exactement une** des deux options est requise (exit 2 sinon).

⚠️ `--keep-last` trie par `metadata["created_at"]` (ISO 8601) si
présent, sinon par id (fallback arbitraire — voir « Limites »).

### `clear` — vidage complet

```bash
forge memory clear --yes
```

Sans `--yes`, la commande refuse et exit 1. C'est volontaire : `clear`
supprime **toute** la mémoire long-terme, sans confirmation
interactive (pas de TTY en CI).

### `download-model` — pré-téléchargement

```bash
forge memory download-model
```

Force `SentenceEmbedder.embed(["warmup"])` avec
`HF_HUB_OFFLINE=0`, ce qui déclenche le téléchargement du modèle si
absent. À lancer une fois avant de passer en offline.

---

## Architecture

Le pipeline :

```text
texte ──► embed ──► vecteur ──► store (ChromaDB) ──► search top-k
                                    │
                                    ▼
                              SearchHit (id, distance, metadata)
```

Chaque étape a une responsabilité unique :

- **`SentenceEmbedder`** — texte → vecteur (`np.ndarray (n, dim)`).
- **`VectorStore`** — vecteur + metadata → persistance ChromaDB.
- **`MemoryRetriever`** — combine les deux, expose `remember`/`search`/`forget`.
- **`MemoryManager`** — point d'entrée haut niveau, rétrocompat bloc 4.
- **`forge memory`** — CLI.

### Arborescence

```text
src/forgecode/
├── core/embedding.py            SentenceEmbedder (primitive neutre)
├── memory/
│   ├── config.py                MemoryConfig (XDG, fail-fast)
│   ├── short_term.py            ShortTermMemory (bloc 4, inchangé)
│   ├── manager.py               MemoryManager (court + long-terme)
│   ├── retrieval.py             MemoryRetriever (top-k strict)
│   ├── vector_store.py          VectorStore (ChromaDB)
│   └── __init__.py              __all__ explicite
└── cli/commands/memory.py       forge memory (5 sous-commandes)
```

---

## Composants

### `MemoryConfig`

Configuration unique, réutilisée par `VectorStore` (D-VS-1).

- `vector_store_path` : défaut = `platformdirs.user_data_dir("forgecode") / "memory"` (XDG, survit à `rm -rf` et `git clean -fdx`).
- `vector_store_collection` : défaut `"default"`.
- **Chemins relatifs refusés** (`MemoryConfigError`) : fail-fast volontaire — on ne devine pas où stocker des données précieuses (D-CONFIG-3).
- **Pas de flag `enabled`/`disabled_by_user`** (D-CONFIG-1) : désinstaller les deps = désactiver. Pas d'état à gérer.

### `SentenceEmbedder`

Primitive de calcul neutre (ni mémoire, ni ranking).

- `embed(texts: list[str]) -> np.ndarray (n, dim)` float32.
- **Lazy** : le modèle n'est chargé qu'au premier `embed()`. `is_available()` = `find_spec`, ne charge rien.
- **`model_factory` injectable** (L1) : les tests n'ont jamais besoin de GPU, disque ou réseau.
- **`local_files_only=True`** par défaut (D-EMB-7) : aucun appel réseau à HF au chargement.
- **Validation de dimension** (D-EMB-4/8) : si le modèle retourne une dim ≠ `_MODEL_DIMS[model_name]`, `RuntimeError`.
- **Modèle inconnu** → `ValueError` à la construction (fail-fast).

### `VectorStore`

Wrapper persistant autour de ChromaDB.

- `add(id, vector, metadata)`, `add_batch(items)`, `get(id)`, `delete(id)`, `search(vector, top_k)`, `count()`, `clear()`, `list_ids()`.
- **`client_factory` injectable** (L1) : les tests utilisent un fake dict en mémoire.
- **`SearchHit`** : `id`, `distance` (Chroma), `metadata`, `property similarity = 1 - distance` (D-VS-3).
- **`is_available()`** = `find_spec("chromadb")`, lazy (D-VS-6).
- **`RuntimeError` explicite** si Chroma absent, **uniquement** quand la factory par défaut est utilisée (D-VS-7). La résilience vit dans `MemoryManager`.
- **`clear()`** = drop + recreate (D-VS-9), pas de `delete(where={})` fragile.

### `MemoryRetriever`

Combine embedder + store pour la recherche top-k.

- `remember(text, metadata) -> str` — génère l'id (`uuid4().hex`).
- `remember_with_id(id, text, metadata)` — pour l'import/migration.
- `search(query, top_k=5) -> list[SearchHit]`.
- `forget(id)`, `clear()`, `count()`, `list_ids()`.
- **Strict** (L4) : lève `RuntimeError` si indisponible. La résilience vit dans `MemoryManager`.
- **Injection contre Protocols** (`EmbedderProtocol`, `VectorStoreProtocol`) — les fakes des tests n'héritent pas des classes concrètes.

### `MemoryManager`

Point d'entrée haut niveau, rétrocompat bloc 4.

- `MemoryManager()` — court-terme seul. Zéro régression sur les tests bloc 4.
- `MemoryManager(config=MemoryConfig())` — tente de construire embedder + store ; si l'un est indisponible → `long_term = None` + WARNING unique.
- `MemoryManager(retriever=fake)` — injection directe (tests, custom).
- `property long_term -> MemoryRetriever | None` — pas d'attribut mutable (D-MGR-5).
- `remember_long_term(text, metadata) -> str | None` — `None` si indisponible, **jamais** de faux id (D-MGR-4).

---

## Patterns de conception

### Strict en bas, résilient en haut (L4)

`SentenceEmbedder`, `VectorStore` et `MemoryRetriever` sont **stricts** :
si une dépendance manque, ils lèvent une `RuntimeError` explicite avec
un message actionnable (`pip install -e ".[semantic]"`).

`MemoryManager` est **résilient** : il détecte l'indisponibilité à la
construction, log un WARNING unique, et dégrade proprement
(`long_term = None`, `remember_long_term() → None`).

**Pourquoi cette asymétrie** :

- **Bas niveau** (embedder, store, retriever) = primitives. Une
  primitive qui échoue silencieusement est un bug caché. Strict, c'est
  la seule option.
- **Haut niveau** (`MemoryManager`) = infrastructure runtime. Il est
  appelé à chaque requête. Crasher parce qu'une dep optionnelle manque
  casserait tout. Dégarder avec un warning, c'est le bon comportement
  à ce niveau.

C'est la même asymétrie que dans `CONTEXT.md` (strict en bas avec
`build_ranker`, résilient en haut avec `ContextManager`).

### Injection contre Protocols (L1)

Les dépendances sont injectables, et les Protocols (`EmbedderProtocol`,
`VectorStoreProtocol`) permettent aux fakes des tests de matcher
structurellement sans hériter des classes concrètes.

Conséquence : **zéro GPU, zéro disque, zéro réseau dans les tests
unitaires**. Les tests d'intégration (`@pytest.mark.integration`) sont
désélectionnés par défaut via `addopts = "-m 'not integration'"`.

### Lazy partout (L2)

- `SentenceEmbedder` : modèle chargé au premier `embed()`.
- `VectorStore` : client Chroma créé au premier accès.
- `MemoryRetriever` : aucune construction dans `__init__`, tout est
  injecté.

Aucune de ces classes ne charge quoi que ce soit à la construction.
Important : `forge memory stats` sur un store vide ne doit **pas**
charger 440 MB de modèle SBERT.

### Pas de flag `enabled` (D-CONFIG-1)

Pas de `MemoryConfig(enabled=False)`. Désactiver la mémoire = ne pas
installer `[semantic]` / `[vector]`. Un flag ajouterait un état à
gérer (`enabled=true` mais deps absentes = que faire ?). L'absence de
deps **est** le signal.

---

## Configuration

`MemoryConfig` est une dataclass `frozen`, pas de JSON externe (à la
différence de `RankingConfig`). Les défauts sont dans le code.

| Champ | Défaut | Notes |
|-------|--------|-------|
| `vector_store_path` | `platformdirs.user_data_dir("forgecode") / "memory"` | XDG, absolu obligatoire |
| `vector_store_collection` | `"default"` | Nom Chroma |
| `top_k` | `5` | Défaut côté `MemoryManager`, pas côté retriever |

**Chemins relatifs refusés** (`MemoryConfigError`). Seuls absolu et
`~` sont acceptés. Les données de mémoire ne doivent pas dépendre du
cwd.

**Localisation par OS** :

- Linux : `~/.local/share/forgecode/memory/`
- macOS : `~/Library/Application Support/forgecode/memory/`
- Windows : `%LOCALAPPDATA%\forgecode\memory\`

---

## Limites connues

- **`prune --keep-last`** : trie par `metadata["created_at"]` si
  présent, sinon par id. Les ids `uuid4` ne sont **pas**
  chronologiques — si l'appelant ne renseigne pas `created_at`,
  `--keep-last N` conserve N ids arbitraires. Solution : passer
  `{"created_at": "<iso8601>"}` à `remember()`.
- **ChromaDB n'est pas multi-process safe** : deux `forge` simultanés
  sur le même `vector_store_path` peuvent se corrompre. Un seul
  process à la fois.
- **Modèle SBERT en cache** : ~90 MB (MiniLM) ou ~440 MB (mpnet).
  Une seule copie partagée entre rankers via `lru_cache` (bloc 6,
  `SBERTRanker`) — mais `SentenceEmbedder` a son propre cache interne,
  donc un `SBERTRanker` + un `MemoryRetriever` dans le même process
  chargent **deux** copies. À unifier au bloc 8.
- **Pas de TTL / pas de purge automatique** : les entrées restent
  indéfiniment. Utiliser `prune` explicitement.
- **Chemin legacy `SBERTRanker`** : au bloc 7 chantier 5, le refactor
  `SBERTRanker → SentenceEmbedder` a dû conserver un chemin legacy
  (via `model_factory`) pour ne pas casser les tests bloc 6. À
  supprimer au bloc 8 quand ces tests seront adaptés.

---

## Questions ouvertes

- **Auto-injection de `created_at`** : `MemoryRetriever.remember()`
  pourrait injecter `created_at` (ISO 8601 UTC) automatiquement dans
  `metadata`. Rend `prune --keep-last` fiable sans dépendre de la
  discipline de l'appelant. À faire au bloc 8.
- **Unification des caches de modèles** : `SBERTRanker` (bloc 6) a son
  propre `lru_cache`, `SentenceEmbedder` (bloc 7) a le sien. Deux
  instances du même modèle si les deux tournent dans le même process.
  À unifier.
- **TTL / purge automatique** : actuellement `prune` explicite
  uniquement. Un `--ttl` global (dans `MemoryConfig`) serait plus
  simple pour l'utilisateur.
- **Recherche hybride** : le retriever actuel combine un seul embedder
  + un seul store. Une recherche hybride (lexical + sémantique sur la
  mémoire) pourrait améliorer le rappel sur les requêtes avec des noms
  propres ou des identifiants exacts.

---

## Références

- ChromaDB : https://docs.trychroma.com/
- sentence-transformers : https://www.sbert.net/
- `all-MiniLM-L6-v2` : Reimers & Gurevych, *Sentence-BERT: Sentence
  Embeddings using Siamese BERT-Networks* (EMNLP 2019).
- Similarité cosinus : `similarity = 1 - distance` pour une collection
  Chroma avec `hnsw:space = "cosine"`.
- PEP 544 : Protocols — sous-typage structurel (utilisé par
  `EmbedderProtocol` et `VectorStoreProtocol`).
- XDG Base Directory Specification (via `platformdirs`).

---

## Mémoire procédurale (bloc 33)

`ProceduralMemory` persiste des `PlanRecord` (plan + issue + fingerprint + timestamp) dans une collection ChromaDB dédiée (`procedural_plans`). Elle permet le **rappel par similarité d'objectif** via SBERT.

### API

```python
from forgecode.memory.procedural import build_default_procedural_memory

memory = build_default_procedural_memory()

# Écriture (succès uniquement, D34.1-06)
await memory.remember(record)

# Lecture filtrée (D34.2-02)
records = await memory.recall(
    "add a test for foo",
    k=3,
    outcome="success",  # optionnel
)

# Stats (D41)
stats = await memory.stats()
# {"total": N, "corrupted_seen": M}
```

### Décisions structurantes

| # | Décision |
|---|---|
| D2 | Collection dédiée `procedural_plans` (pas `facts`) |
| D3 | Embedding de l'objectif (pas du plan entier) |
| D4 | Succès ET échecs mémorisés |
| D30 | `Outcome = Literal["success", "failure"]` |
| D32 | `compute_fingerprint(workspace)` = SHA256 des `*.py` sous `src/forgecode/` |
| D34 | `timestamp` ISO 8601 UTC |
| D35 | `record_id` déterministe (SHA256 tronqué) |
| D39 | `embedder` injecté (partage avec `MemoryRetriever`) |
| D41 | `recall` skip les records corrompus, compte |
| D43 | `ProceduralMemory` ne calcule **pas** le fingerprint |
| D34.2-02 | `recall(..., *, outcome=None)` — filtre après tri, avant troncature |
| D34.2-03 | `build_default_procedural_memory()` — factory composition root |
| D34.2-07 | `recall` utilise `VectorStore.search` (pas `.query`) |

### Opt-in en production

`enable_procedural_memory=False` par défaut (SBERT ~400 MB). Activer via :

```bash
forge chat --autonomous --recall -p "..."
```

ou :

```python
config = OrchestratorConfig(
    enable_procedural_memory=True,
    use_autonomous_planner=True,
)
```

### Limites assumées

- **L10** : `remember`/`recall`/`forget` sont `async` alors que `VectorStore` et `SentenceEmbedder` sont sync.
- **L12** : pas de TTL/pruning. La collection peut grossir sans borne.
- **L14** : `plan_json` bornée par `MAX_PLAN_STEPS` (~7500 octets).

---
