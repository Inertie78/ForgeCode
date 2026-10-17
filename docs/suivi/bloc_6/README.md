# Bloc 6 — Context Engine

**Statut** : ✅ terminé (2026-10-17).
**Objectif** : ranking multi-stratégies + summarizer hybride.
**Durée réalisée** : ~22h (8 chantiers + hook bonus).
**Dépendances** : blocs 1–5 (terminés).
**Suite** : Bloc 7 (Memory long-terme, RAG simplifié).

---

## Contexte

Le Context Engine est responsable de :

- scanner le workspace (`FileScanner`)
- ranker les fichiers par pertinence (`ranking/`, 4 stratégies)
- lire les fichiers (`ContextFileReader`, sandboxé)
- résumer les fichiers trop gros (`summarizer/`, hybride AST + LLM)
- packer dans un budget de tokens (`ContextBuilder`, `TokenBudget`)
- produire un manifest traçable (`ContextBundle`)

L'orchestrateur est `ContextManager`.

---

## État final

### Composants livrés

| Composant | Statut | Notes |
|-----------|--------|-------|
| `context_manager.py` | ✅ | Intégration ranking + fallback gracieux |
| `context_builder.py` | ✅ | `build_bundle()` avec manifest (`included`/`dropped`/`summarized`) |
| `tokenizer.py` | ✅ | `HeuristicEstimator` + `TiktokenEstimator` + `TokenBudget` |
| `file_scanner.py` | ✅ | Scan récursif |
| `file_reader.py` | ✅ | Lecture sandboxée |
| `file_scorer.py` | ✅ | Scorer lexical historique (utilisé par `LexicalRanker`) |
| `summarizer/` | ✅ | 4 modules : `models`, `ast_extractor`, `regex_extractor`, `core` |
| `ranking/` | ✅ | 9 modules : `base`, `tokenizer`, `lexical`, `bm25`, `sbert`, `hybrid`, `config`, `factory`, `__init__` |

### Stratégies de ranking

| Stratégie | Statut | Dépendance | Notes |
|-----------|--------|-----------|-------|
| `lexical` | ✅ | aucune | Wrap `FileScorer`. Rappel élevé, précision faible. |
| `bm25` | ✅ | aucune (from scratch) | Okapi BM25, tokenizer code-aware. |
| `sbert` | ✅ | `sentence-transformers` (extra `[semantic]`) | Encode les résumés, cosine similarity. |
| `hybrid` | ✅ | aucune (RRF) | Fusion pondérée des 3 précédents. |

### Configuration

`config/ranking.json` contrôle :

- stratégie par défaut (`"hybrid"` depuis le chantier 7)
- paramètres BM25 (`k1`, `b`)
- modèle SBERT + cache folder + liste blanche
- stratégies et poids de la fusion hybride

---

## Les 8 chantiers

| # | Chantier | Livrables | Statut | Commit |
|---|----------|-----------|--------|--------|
| 1 | Summarizer hybride + branchement | `summarizer/`, modif `context_builder.py` | ✅ | `d1d1502` |
| 2 | Abstraction `FileRanker` Protocol | `ranking/base.py`, `ranking/lexical.py`, `ranking/factory.py` | ✅ | `71af31a` |
| 3 | `LexicalRanker` natif | fusionné dans 2 | ✅ | — |
| 4 | `BM25Ranker` | `ranking/bm25.py`, `ranking/tokenizer.py` | ✅ | `bd990e1` |
| 5 | `SBERTRanker` | `ranking/sbert.py`, `ranking/config.py` | ✅ | `f81d0a6` |
| 6 | `HybridRanker` RRF | `ranking/hybrid.py`, modif `factory.py` | ✅ | `16216f2` |
| 7 | Intégration + migration | modif `context_manager.py`, `config.py` | ✅ | `95426e5` |
| 8 | Documentation | `docs/CONTEXT.md`, `journal.md` | ✅ | commit doc final |
| — | Hook path header (bonus) | `.pre-commit-config.yaml`, `scripts/check_path_header.py` | ✅ | `8dc63f9` |

Ordre suivi : 1 → 2 → (3 fusionné) → 4 → 5 → 6 → 7 → 8.

---

## Architecture finale

### Ranking

```
core/context/ranking/
├── __init__.py          # Ré-exports + __all__
├── base.py              # Protocols FileRanker + FileReader
├── tokenizer.py         # tokenize_code() code-aware
├── lexical.py           # LexicalRanker (wrap FileScorer)
├── bm25.py              # BM25Ranker (Okapi from scratch)
├── sbert.py             # SBERTRanker (sentence-transformers)
├── hybrid.py            # HybridRanker (RRF pondéré)
├── config.py            # RankingConfig + sous-configs + loader
└── factory.py           # build_ranker(strategy, reader, summarizer, config)
```

### Configuration (`RankingConfig`)

```python
@dataclass(frozen=True, slots=True)
class RankingConfig:
    strategy: Literal["lexical", "bm25", "sbert", "hybrid"] = "lexical"
    bm25: BM25Config = field(default_factory=BM25Config)
    sbert: SBERTConfig = field(default_factory=SBERTConfig)
    hybrid: HybridConfig = field(default_factory=HybridConfig)
```

Sous-configs :

```python
@dataclass(frozen=True, slots=True)
class BM25Config:
    k1: float = 1.5
    b: float = 0.75

@dataclass(frozen=True, slots=True)
class SBERTConfig:
    model: str = "all-MiniLM-L6-v2"
    cache_folder: str = "~/models/sbert"          # ~ expansé à l'usage
    available_models: tuple[str, ...] = DEFAULT_SBERT_MODELS

@dataclass(slots=True)
class HybridConfig:
    fusion: Literal["rrf"] = "rrf"
    strategies: tuple[str, ...] = ("bm25", "sbert")
    weights: dict[str, float] = field(...)        # lexical=0.5, autres=1.0
    rrf_k: int = 60
```

### Summarizer (`ContextSummarizer`)

- Extraction AST : imports, classes, signatures, docstring module.
- Hook LLM optionnel (synchrone, timeout 5s par défaut).
- Fallback regex si AST échoue (jamais de drop).
- Cap à 500 KB pour éviter `MemoryError`.
- Rendu via `ContextSummary.to_prompt()`.

---

## Décisions actées (bloc 6)

Tableau récapitulatif. Les détails (justifications, alternatives)
sont dans `journal.md`.

| # | Décision | Raison |
|---|----------|--------|
| D1-D5 | Résumé hybride, `frozen+slots`, timeout 5s, `is_summarized`, fallback regex | Robustesse + observabilité |
| D6 | Split du summarizer en 4 modules | Respect de la contrainte <500 LOC |
| D7 | Cap AST à 500 KB | `MemoryError` sur input pathologique |
| D8 | Rendu manuel des signatures | `ast.unparse` peu fiable en 3.11 |
| D9 | `FileRanker` = `Protocol` | Typage structurel |
| D10 | Interface sync | Cohérent avec `FileScorer` / `ContextBuilder` |
| D11 | Politique dépendances externes | Installation one-time, runtime offline |
| D12 | Score strictement > 0 | Contrat de sortie |
| D13 | Tri déterministe (desc score, asc path) | Reproductibilité |
| D14 | `LexicalRanker` wrap `FileScorer` | Composition, pas de réécriture |
| D15 | `build_ranker(strategy, ...)` factory | Extensibilité |
| D17-D22 | BM25 from scratch, tokenizer code-aware, reader injectable, caps | Maîtrise totale |
| D23-D32 | SBERT : extra `[semantic]`, summary encoding, lazy loading, `available_models` | Mesure + contrôle |
| D33-D39 | Hybrid : RRF pondéré, `weights` dict, `ranker_factory`, `k=60` | Pondération sans mesure préalable |
| D40-D48 | ContextManager : strategy override, fallback gracieux, `is_summarized` | Robustesse runtime |
| D-DOC-LANG | Documentation en français, docstrings en anglais | Convention projet |
| D-TreeSitter | Pin `<0.22` (vrai fix en bloc ultérieur) | Compatibilité |

---

## Contraintes respectées

- ✅ Rétrocompatibilité stricte : 2642 tests initiaux → 2838 (+196), aucune régression.
- ✅ Pre-commit 8/8 à chaque commit (7 hooks + `check-path-header`).
- ✅ Fichier > 500 LOC interdit (max : `bm25.py` 234, `test_context_ranking_hybrid.py` 314).
- ✅ Xenon : 0 bloc C.
- ✅ Un chantier = un commit atomique (9 commits).
- ✅ Documentation mise à jour à chaque dette fermée.

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Durée totale | ~22h (8 chantiers + hook bonus) |
| Commits | 9 (`d1d1502`, `71af31a`, `bd990e1`, `8dc63f9`, `16f6eb2`, `f81d0a6`, `16216f2`, `95426e5`, + doc final) |
| Tests ajoutés | +196 |
| LOC src ajoutées | ~2500 |
| LOC tests ajoutées | ~1800 |
| Fichiers > 500 LOC | 0 |
| Pylint | 10/10 |
| Pyright | 0 erreur |
| Xenon | 0 bloc C |

---

## Dette technique tracée

### `tree-sitter-languages` abandonné

Voir `journal.md` section **D-TreeSitter**.

- **Statut** : pinné `tree-sitter>=0.21.3,<0.22` dans `pyproject.toml`.
- **Vrai fix** : migration vers `tree-sitter-python`, `tree-sitter-javascript`, `tree-sitter-typescript` (bloc 15 ou 24).

### `FileScorer` legacy

`FileScorer` reste utilisé par `LexicalRanker` (D14). Pas déprécié.
Aucune raison de le déprécier : il **est** la stratégie lexicale.

---

## Journal

Voir `journal.md` (décisions complètes, blocages, leçons apprises).

---

## Suite

**Bloc 7 — Memory long-terme (RAG simplifié)** :
- Stockage d'embeddings de documents (ChromaDB)
- Retrieval par similarité sémantique
- Réutilise `SBERTRanker` pour les embeddings

Voir `docs/ROADMAP.md` pour la séquence complète.
