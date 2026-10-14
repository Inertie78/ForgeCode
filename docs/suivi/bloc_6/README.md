# Bloc 6 — Context Engine

**Statut** : en cours
**Objectif** : ranking multi-stratégies + summarizer hybride
**Durée estimée** : 20h (8 chantiers)
**Dépendances** : blocs 1–5 (terminés)

---

## Contexte

Le Context Engine est responsable de :

- scanner le workspace (`FileScanner`)
- scorer les fichiers par pertinence (`FileScorer`)
- lire les fichiers (`ContextFileReader`)
- packer dans un budget de tokens (`ContextBuilder`, `TokenBudget`)
- produire un manifest traçable (`ContextBundle`)

## État actuel

- `context_manager.py` : OK
- `context_builder.py` : OK (`ContextBuilder` + `ContextBundle` avec manifest)
- `tokenizer.py` : OK (`HeuristicEstimator` + `TiktokenEstimator` + `TokenBudget`)
- `file_scanner.py` : OK
- `file_reader.py` : OK (sandbox-aware)
- `file_scorer.py` : OK (lexical basique)
- `summarizer.py` : VIDE

## Ce qui manque

- `summarizer.py` (0 LOC)
- Abstraction `FileRanker`
- BM25, SBERT, Hybride RRF
- `docs/CONTEXT.md`

---

## Les 8 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | Summarizer hybride + branchement | `summarizer.py`, modif `context_builder.py` | 4h |
| 2 | Abstraction `FileRanker` Protocol | `ranking/base.py` | 3h |
| 3 | `LexicalRanker` | `ranking/lexical.py` | 3h |
| 4 | `BM25Ranker` | `ranking/bm25.py` | 3h |
| 5 | `SBERTRanker` | `ranking/sbert.py` | 3h30 |
| 6 | `HybridRanker` RRF | `ranking/hybrid.py` + `factory.py` | 3h |
| 7 | Intégration + migration | modif `context_manager.py`, `config.py` | 4h30 |
| 8 | Documentation | `docs/CONTEXT.md` | 3h30 |

Ordre A validé : 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8.

---

## Architecture cible

### Ranking (à partir du chantier 2)

```
core/context/ranking/
├── __init__.py
├── base.py          # Protocol FileRanker
├── lexical.py       # wrap FileScorer
├── bm25.py          # rank_bm25
├── sbert.py         # extra [semantic]
├── hybrid.py        # RRF
└── factory.py       # build_ranker(config)
```

### Config cible

```python
class RankingConfig:
    strategy: Literal["lexical", "bm25", "sbert", "hybrid"] = "lexical"
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    sbert_model: str = "all-MiniLM-L6-v2"
    hybrid_fusion: Literal["rrf", "weighted"] = "rrf"
    hybrid_alpha: float = 0.5
```

### Summarizer (chantier 1)

`ContextSummarizer` :

- extraction AST : imports, classes, signatures, docstring module
- hook LLM optionnel injectable (`summarizer_fn`)
- fallback déterministe si LLM absent/échoue
- fallback regex si AST échoue

---

## Décisions actées (bloc 6)

| # | Décision | Raison |
|---|----------|--------|
| 1 | `FileRanker` = Protocol | Typage structurel |
| 2 | `ContextSummary` = `@dataclass(frozen=True, slots=True)` | Immutabilité + perf |
| 3 | Timeout LLM = 5s configurable | Bon compromis |
| 4 | `is_summarized: bool` dans `ContextFile` | Trace + LLM voit le résumé |
| 5 | Fallback regex si AST échoue | Robustesse |

---

## Contraintes

- Rétrocompatibilité stricte : aucun test existant ne doit casser
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique

---

## Journal

Voir `journal.md`.
