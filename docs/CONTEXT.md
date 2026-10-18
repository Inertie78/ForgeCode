# Context Engine — Architecture

Moteur de contexte ForgeCode — scan, ranking, lecture, assemblage.

**Statut** : implémenté (Bloc 6, terminé).
**Auteur** : inertie.
**Dernière mise à jour** : 2026-10-18.
**Périmètre** : `src/forgecode/core/context/`.

---

## Vue d'ensemble

Le Context Engine construit l'entrée du LLM à partir du workspace, en
sélectionnant les fichiers les plus pertinents et en les assemblant
dans un budget de tokens. Le pipeline est :

```
scan ──► ranking ──► lecture ──► résumé (si besoin) ──► assemblage
```

Chaque étape a une responsabilité unique, et le pipeline est
orchestré par `ContextManager`. L'étape de **ranking** est
pluggable : quatre stratégies sont disponibles (lexical, BM25,
SBERT, hybride) et sélectionnables via `config/ranking.json`.

Principes de conception :

- **Composable** : chaque étape peut être remplacée ou testée en
  isolation.
- **Déterministe** : à entrée égale, la sortie est reproductible
  (les égalités de score sont départagées par chemin croissant,
  voir plus bas).
- **Robuste** : les fichiers illisibles sont ignorés, les fichiers
  trop gros sont résumés, les dépendances optionnelles manquantes
  dégradent gracieusement.
- **Observable** : `ContextBundle` porte un manifeste avec trois
  ensembles disjoints (`included`, `dropped`, `summarized`) — tout
  chemin candidat non vide finit dans exactement un des trois.

---

## Arborescence

```
src/forgecode/core/context/
├── context_manager.py      Orchestrateur (scan → ranking → assemblage)
├── context_builder.py      Assemblage budgété + ContextBundle
├── tokenizer.py            Estimation de tokens (Heuristique + Tiktoken)
├── file_scanner.py         Scan récursif du workspace
├── file_reader.py          Lecteur sandboxé
├── file_scorer.py          Scorer lexical historique (encore utilisé par LexicalRanker)
├── summarizer/             Résumeur hybride AST + hook LLM optionnel
│   ├── models.py           ContextSummary / ClassSummary / FunctionSummary
│   ├── ast_extractor.py    Extraction AST déterministe
│   ├── regex_extractor.py  Extraction regex de secours
│   └── core.py             ContextSummarizer (orchestration + hook LLM)
└── ranking/                Ranking multi-stratégies
    ├── base.py             Protocols FileRanker + FileReader
    ├── tokenizer.py        Tokenizer code-aware (pour BM25)
    ├── lexical.py          LexicalRanker (wrap de FileScorer)
    ├── bm25.py             BM25Ranker (Okapi, from scratch)
    ├── sbert.py            SBERTRanker (sentence-transformers)
    ├── hybrid.py           HybridRanker (RRF pondéré)
    ├── config.py           RankingConfig + sous-configs + loader
    └── factory.py          build_ranker(strategy, reader, summarizer, config)
```

---

## Composants

### `ContextManager` (orchestrateur)

Point d'entrée haut niveau. Sa méthode publique :

```python
async def build_context(self, query: str) -> list[dict[str, Any]]
```

Retourne une liste de dictionnaires avec `path`, `content`, `score`
et `is_summarized` (vrai quand `content` est un résumé et non le
fichier complet).

Paramètres de construction :

```python
ContextManager(
    workspace_root: str,
    max_tokens: int = 4096,
    strategy: str | None = None,           # override explicite
    ranking_config: RankingConfig | None = None,
    summarizer: ContextSummarizer | None = None,
)
```

Le manager construit son ranker **une seule fois**, à la
construction, avec une chaîne de fallback gracieuse (voir plus bas).
Si un `strategy` explicite est fourni, il override
`ranking_config.strategy`.

### `ContextBuilder` (assemblage)

Prend une liste classée de `(path, score)` et un reader, et
assemble les fichiers dans le budget de tokens. Les fichiers trop
gros sont résumés si un summarizer est fourni (sinon : droppés).
Produit un `ContextBundle` avec le manifeste.

Invariants du `ContextBundle` :

- `included`, `dropped`, `summarized` sont deux à deux disjoints.
- Leur union égale l'ensemble des chemins candidats **non vides**.
- Les fichiers vides (whitespace seul) n'apparaissent dans aucun
  des trois ensembles.

### `summarizer/` (résumé)

Produit un résumé structurel compact d'un fichier Python : imports,
noms de classes + méthodes publiques, noms de fonctions +
signatures, docstring de module. Quand un résumé dépasse le budget,
le fichier est droppé (jamais tronqué).

- **AST d'abord**, déterministe.
- **Fallback regex** si `ast.parse` échoue.
- **Hook LLM optionnel**, synchrone, timeout dur (défaut 5s).
- **Cap** : le parsing AST est sauté au-delà de 500 KB de contenu
  pour éviter un `MemoryError` sur des inputs pathologiques.

Le rendu du résumé (`ContextSummary.to_prompt()`) est le texte
injecté dans le prompt LLM.

### `ranking/` (ranking)

Stratégies de ranking pluggables. Toutes implémentent le Protocol
`FileRanker` :

```python
class FileRanker(Protocol):
    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]: ...
```

Contrat :

- La sortie est **triée par score décroissant**, égalités
  départagées par **chemin croissant** (déterministe).
- Tous les scores sont **strictement > 0**.
- La sortie est **commutative avec l'ordre d'entrée** : seul le
  rang de chaque fichier importe, pas l'ordre d'entrée.

---

## Stratégies de ranking

### `lexical` — LexicalRanker

Wrap du `FileScorer` historique. Score basé sur :

- match du nom de fichier (+3.0)
- match du chemin (+1.5)
- matches de mots-clés
- bonus d'extension (+1.0 pour code, +0.8 pour config, +0.5 pour doc)
- bonus de profondeur (fichiers proches de la racine mieux notés)

**Limite connue** : les bonus structurels (extension, profondeur)
s'appliquent **inconditionnellement**. Un fichier `.py` en surface
obtient un score minimum de 1.6, même sans aucun match sur la
requête. Rappel élevé, précision faible.

**Mitigation** : dans la fusion hybride, `LexicalRanker` reçoit un
poids par défaut de **0.5** (voir plus bas).

### `bm25` — BM25Ranker

Okapi BM25, implémenté from scratch (aucune dépendance externe).

- Variante d'IDF : **Robertson & Spärck Jones** (`ln(1 + ...)`,
  évite les IDF négatifs).
- Paramètres ajustables `k1` (défaut 1.5) et `b` (défaut 0.75).
- Nécessite un `FileReader` (lit le contenu des fichiers pour
  construire l'index).
- Tokenizer : code-aware (split `snake_case`, split `CamelCase`,
  digits préservés si longueur >= 2, pas de stopwords NLP).
- Caps : `max_file_bytes = 500_000`, `max_files = 10_000`.

Précision élevée, rappel faible. Optimal pour des requêtes avec
des termes concrets.

### `sbert` — SBERTRanker

Ranking sémantique via `sentence-transformers` (dépendance optionnelle).

- Encode les **résumés de fichiers** (via `summarizer/`), pas le
  contenu brut. Raison : `all-mpnet-base-v2` a une limite de 512
  tokens ; les fichiers source la dépassent. Les résumés rentrent,
  coûtent ~20× moins cher à encoder, et préservent le sens
  structurel.
- Similarité cosinus entre l'embedding de la requête et celui du
  résumé.
- Chargement paresseux du modèle (premier appel à `rank()`, pas
  dans `__init__`).
- Modèle configurable (défaut `all-mpnet-base-v2`) et dossier de
  cache.
- **Cache process-wide** : `_cached_default_model_factory` (via
  `lru_cache(maxsize=4)`) partage l'instance `SentenceTransformer`
  entre les rankers qui utilisent la même config. Évite 2
  chargements quand on benche `sbert` + `hybrid`.
- **Mode offline** : `local_files_only=True` par défaut. Aucun
  appel réseau à HuggingFace au chargement. Le modèle doit déjà
  être dans `cache_folder` (voir `make context-rank-download-all`).
- Dépendance optionnelle : `pip install -e ".[semantic]"`.

**Benchmark** (D-RANK-4) : `all-mpnet-base-v2` surpasse
`all-MiniLM-L6-v2` sur 4/5 métriques (hit@1 +36 %, mrr +14 %,
ndcg@10 +10 %). Voir la section « Benchmarks » plus bas.

Précision sémantique. Complète BM25 (modes d'échec différents).

### `hybrid` — HybridRanker

**Reciprocal Rank Fusion** pondéré (RRF) :

```
score(doc) = Σ_r  poids_r · 1 / (k + rang_r(doc))
```

- `k = 60` (Cormack et al., SIGIR 2009), fixé par convention.
- `poids_r` vient de `config.hybrid.weights`, normalisés pour que
  leur somme fasse 1.
- `strategies` par défaut = `("bm25", "sbert")` (signaux
  complémentaires).
- `weights` par défaut = `{"lexical": 0.5, "bm25": 1.0, "sbert": 1.0}`
  (lexical sous-pondéré pour mitiger ses bonus inconditionnels).

RRF est **invariant à l'échelle** (seuls les rangs importent),
**commutatif** (l'ordre des stratégies n'affecte pas le score), et
**robuste** (pas de normalisation des scores bruts nécessaire).

---

## Chaîne de fallback (robustesse runtime)

`ContextManager` construit son ranker avec un **fallback gracieux** :

```
configuré → (chaîne de fallback) → lexical
```

Chaînes :

| Configuré | Chaîne |
|-----------|--------|
| `hybrid` | `hybrid → bm25 → lexical` |
| `sbert` | `sbert → bm25 → lexical` |
| `bm25` | `bm25 → lexical` |
| `lexical` | `lexical` |

Si un fallback est appliqué, un seul **WARNING** est loggé au
démarrage. Aucun fallback silencieux.

**Pourquoi le manager a un fallback mais pas `build_ranker`** :

- `build_ranker(strategy, ...)` est un **builder bas niveau**. Il
  honore strictement son argument : si l'appelant demande `hybrid`,
  il obtient `hybrid` ou une erreur. C'est le bon comportement
  pour les tests et pour le code qui veut contrôler exactement ce
  qu'il reçoit.
- `ContextManager` est de l'**infrastructure runtime** : il est
  appelé à chaque requête, dans l'orchestrateur, dans chaque
  agent. Crasher parce qu'une dépendance optionnelle manque
  casserait toute l'app. Dégarder la qualité du ranking avec un
  warning est le bon comportement à ce niveau.

C'est une **asymétrie délibérée** : strict en bas, résilient en
haut.

---

## Configuration

`config/ranking.json` est chargé au démarrage par
`load_ranking_config()` (cached par process). Toutes les clés sont
optionnelles ; les clés manquantes retombent sur les défauts.

```json
{
    "strategy": "sbert",
    "bm25": {
        "k1": 1.5,
        "b": 0.75
    },
    "sbert": {
        "model": "all-mpnet-base-v2",
        "cache_folder": "~/models/sbert",
        "available_models": [
            "all-MiniLM-L6-v2",
            "all-mpnet-base-v2"
        ],
        "local_files_only": true
    },
    "hybrid": {
        "fusion": "rrf",
        "strategies": ["bm25", "sbert"],
        "weights": {
            "lexical": 0.5,
            "bm25": 1.0,
            "sbert": 1.0
        }
    }
}
```

- `strategy` : stratégie par défaut pour `ContextManager`.
  Override possible par instance via `ContextManager(strategy=...)`.
  **Défaut : `sbert`** (D-RANK-1, justifié par benchmark).
- `sbert.model` : **Défaut : `all-mpnet-base-v2`** (D-RANK-4).
  Doit figurer dans `available_models`.
- `sbert.cache_folder` : `~` est expansé via `os.path.expanduser`.
  Chaîne vide → utilise le cache Hugging Face par défaut
  (`HF_HOME`).
- `sbert.local_files_only` : **Défaut : `true`**. Aucun appel
  réseau à HuggingFace au chargement (D-SBERT-OFFLINE). Le modèle
  doit déjà être en cache.
- `sbert.available_models` : liste blanche. `model` doit y figurer.

Validation : les sous-configs valident leurs propres valeurs
(`__post_init__`). Les valeurs invalides retombent sur les défauts
avec un **warning** (pas de crash sur config invalide).

---

## Benchmarks

Le benchmark de ranking de contexte (`make context-rank-*`) compare
les stratégies sur 30 queries du codebase ForgeCode (752 fichiers).

### Résultats (D-RANK-4, 2026-10-18)

| Strategy | hit@1 | hit@3 | hit@5 | mrr | ndcg@10 |
|----------|-------|-------|-------|-----|---------|
| `lexical` | 0.300 | 0.500 | 0.500 | 0.407 | 0.461 |
| `bm25` | 0.067 | 0.433 | 0.567 | 0.260 | 0.345 |
| **`sbert`** | **0.500** | **0.700** | **0.800** | **0.614** | **0.682** |
| `hybrid` | 0.333 | 0.600 | 0.667 | 0.483 | 0.537 |

**Conclusion** : `sbert` gagne sur **toutes** les métriques.
`bm25` perd (hit@1 = 0.067, trop précis). `hybrid` (RRF) fait
moins bien que `sbert` pur (BM25 pollue).

### Comparaison des modèles SBERT

| Modèle | hit@1 | mrr | ndcg@10 |
|--------|-------|-----|---------|
| `all-MiniLM-L6-v2` | 0.367 | 0.538 | 0.617 |
| **`all-mpnet-base-v2`** | **0.500** | **0.614** | **0.682** |

**Gain** : +36 % sur hit@1, +14 % sur mrr, +10 % sur ndcg@10.
`all-mpnet-base-v2` est **4× plus gros** (440 MB vs 90 MB) mais
**nettement meilleur**. D-RANK-4 tranché en sa faveur.

### Commandes

```
make context-rank                  # 4 stratégies (sbert gagne)
make context-rank-sbert-mpnet      # bench mpnet
make context-rank-sbert-minilm     # bench MiniLM
make context-rank-reports          # rapport Markdown + JSON
make context-rank-download-all     # télécharger les 2 modèles SBERT
```

Les cibles utilisent `HF_HUB_OFFLINE=1` (offline par défaut). Le
modèle doit être en cache (voir `make context-rank-download-all`).

---

## Invariants du manifeste

`ContextBundle` expose trois tuples pour l'observabilité :

- `included` : le contenu complet tient dans le budget.
- `summarized` : le résumé tient dans le budget (le contenu a été
  résumé).
- `dropped` : ni contenu ni résumé ne tient.
- `query` : la requête originale, propagée pour le logging et le
  replay.

Invariants :

- `included ∩ dropped = ∅`
- `included ∩ summarized = ∅`
- `dropped ∩ summarized = ∅`
- `included ∪ dropped ∪ summarized = {chemins candidats non vides}`

Les fichiers vides (après `.strip()`) sont exclus des trois
ensembles.

---

## Références

- BM25 : Robertson & Spärck Jones, *Simple, Proven Approaches to
  Text Retrieval* (1994).
- RRF : Cormack, Clarke, Buettcher, *Reciprocal Rank Fusion
  Outperforms Condorcet and Individual Rank Learning Methods*
  (SIGIR 2009).
- mpnet : Song et al., *MPNet: Masked and Permuted Pre-training
  for Language Understanding* (NeurIPS 2020).
- PEP 544 : Protocols — sous-typage structurel (utilisé par
  `FileRanker` et `FileReader`).

---

## Questions ouvertes

- **Cache pour l'index BM25 / les embeddings SBERT ?** Actuellement
  aucun cache (mesuré : 0.39s pour 200 fichiers sur GPU). À
  revisiter si l'usage réel montre un goulot (Bloc 7+).
- **Cache `SentenceTransformer`** : implémenté via `lru_cache`
  (D-SBERT-CACHE). Le 2ᵉ ranker (ex. `hybrid`) partage l'instance
  du 1ᵉʳ (ex. `sbert`). Gain : ~30s sur le bench.
- **Migration `tree-sitter`** : `tree-sitter-languages` n'est plus
  maintenu et est pinné à `tree-sitter<0.22`. Migration vers les
  packages individuels `tree-sitter-*` = futur chantier.
- **Sélection dynamique de stratégie** : actuellement statique
  (config ou argument de constructeur). Pourrait s'adapter aux
  caractéristiques de la requête (Bloc 30, Productization).
