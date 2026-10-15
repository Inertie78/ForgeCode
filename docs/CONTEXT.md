# docs/CONTEXT.md

Context Engine — architecture and design decisions.

**Status**: draft (Bloc 6, in progress).
**Owner**: inertie.
**Last updated**: 2026-10-15.

---

## Overview

The Context Engine builds the LLM input from the workspace:

    scan → score/rank → read → summarize → build

Components (in `src/forgecode/core/context/`):

| Module | Role |
|--------|------|
| `file_scanner.py` | Recursive workspace scan |
| `file_scorer.py` | Legacy lexical scorer (deprecated at end of Bloc 6) |
| `file_reader.py` | Sandboxed file reader |
| `tokenizer.py` | Token estimation + budget |
| `summarizer/` | Hybrid AST + optional LLM summarizer |
| `ranking/` | Multi-strategy ranking |
| `context_builder.py` | Token-budgeted packing |
| `context_manager.py` | High-level orchestrator |

---

## Ranking strategies (Bloc 6)

### Contract — `FileRanker` Protocol

```python
class FileRanker(Protocol):
    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]: ...
```

- Input: candidate file paths, workspace root, user query
- Output: list of `(path, score)`, sorted descending by score,
  ties broken by ascending path, all scores strictly > 0
- Determinism: same input → same output, always

### Implemented strategies

| Strategy | Module | Deps | Notes |
|----------|--------|------|-------|
| `lexical` | `ranking/lexical.py` | none | Wraps `FileScorer`. Structural bonuses (extension, depth) are unconditional. High recall, low precision. |
| `bm25` | `ranking/bm25.py` | none (from scratch) | Okapi BM25, R-S-J IDF variant. Reader injectable. High precision. |
| `sbert` | `ranking/sbert.py` | `sentence-transformers` | Semantic similarity. Encodes summaries, not raw files. |
| `hybrid` | `ranking/hybrid.py` | none (RRF) | Fuses the above. |

### Factory

```python
build_ranker(strategy, reader=None, summarizer=None) -> FileRanker
```

- `lexical`: reader and summarizer ignored
- `bm25`: reader required
- `sbert`: reader required, summarizer required
- `hybrid`: TBD (chantier 6)

---

## SBERTRanker (chantier 5)

### Decisions (D-SBERT-1 to D-SBERT-7)

| # | Decision |
|---|----------|
| 1 | `sentence-transformers` via extra `[semantic]` |
| 2 | `ImportError` if missing — no silent fallback |
| 3 | No cache at chantier 5; measure at chantier 7 |
| 4 | Encode the **summary** (via `ContextSummarizer`), not the raw file |
| 5 | `SBERTRanker(reader, summarizer, model_name="all-MiniLM-L6-v2")` |
| 6 | Cosine similarity between query embedding and summary embedding |
| 7 | `build_ranker("sbert", reader=..., summarizer=...)` — explicit deps |

### Why encode summaries (D-SBERT-4)

- `all-MiniLM-L6-v2` has a 512-token limit; most source files exceed it.
- Naive truncation loses the tail; chunking + averaging is more code
  and less interpretable.
- The `ContextSummarizer` (chantier 1) already produces a compact
  structural representation (~200-500 tokens) that fits.
- Cost: encoding 500 tokens vs. 10,000 — 20x cheaper.

### Dependencies

Add to `pyproject.toml`:

```toml
[project.optional-dependencies]
semantic = ["sentence-transformers>=2.0"]
```

Install with:

```bash
pip install -e ".[semantic]"
```

---

## Manifest invariants (ContextBundle)

Every non-empty candidate path ends up in exactly one of:

- `included` — full content fit in budget
- `summarized` — summary fit in budget (content was summarized)
- `dropped` — neither content nor summary fit

Empty files are in none of the three.

---

## Open questions

- **Chantier 6**: Should `HybridRanker` use pure RRF or weighted RRF?
  See `docs/suivi/bloc_6/journal.md` — "Note ouverte pour le chantier 6".
- **Chantier 7**: Cache for BM25 index and SBERT embeddings?
  Measure first (`scripts/benchmark_sbert.py`).
- **Chantier 7**: Migrate `ContextManager` to use `ranking` package.
  Deprecate `FileScorer` (keep as fallback for `lexical`).

---

## References

- BM25: Robertson & Spärck Jones, "Simple, Proven Approaches to Text Retrieval" (1994)
- RRF: Cormack et al., "Reciprocal Rank Fusion outperforms Condorcet" (SIGIR 2009)
- MiniLM: Wang et al., "MiniLM: Deep Self-Attention Distillation" (2020)
