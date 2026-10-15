# Reprise Bloc 6 — Chantier 5 (SBERTRanker)

## Contexte

- **Projet** : ForgeCode (clone open source de Claude Code, Python 3.12+, async-first)
- **Repo** : github.com/Inertie78/ForgeCode
- **HEAD** : `8dc63f9` (à jour avec origin/master)
- **Tests** : 2781 passed
- **Pre-commit** : 8/8 (avec `check-path-header`)
- **Contraintes** : < 500 LOC/fichier, Pylint 10/10, Pyright 0, Xenon 0 C

## Bloc 6 — état d'avancement

| # | Chantier | Statut |
|---|----------|--------|
| 1 | Summarizer hybride | ✅ d1d1502 |
| 2 | FileRanker Protocol + Lexical | ✅ 71af31a |
| 4 | BM25Ranker | ✅ bd990e1 |
| — | Hook path header | ✅ 8dc63f9 |
| **5** | **SBERTRanker** | **🚧 en cours** |
| 6 | HybridRanker RRF | à venir |
| 7 | Intégration ContextManager | à venir |
| 8 | Documentation | à venir |

## Chantier 5 — plan

### Décisions actées

- D-SBERT-1 : `sentence-transformers` via extra `[semantic]`
- D-SBERT-2 : `ImportError` si absent (pas de fallback silencieux)
- D-SBERT-3 : pas de cache au chantier 5 (mesure reportée au chantier 7)
- D-SBERT-4 : encoder le **summary** via `ContextSummarizer`
- D-SBERT-5 : `SBERTRanker(reader, summarizer, model_name="all-MiniLM-L6-v2")`
- D-SBERT-6 : similarité cosinus
- D-SBERT-7 : `build_ranker("sbert", reader=..., summarizer=...)`

### Étape 1 — Sur le PC fixe

1. Clone le repo :

   ```bash
   cd ~/Documents/programmation/
   git clone git@github.com:Inertie78/ForgeCode.git
   cd ForgeCode
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

2. Installe `sentence-transformers` :

   ```bash
   pip install sentence-transformers
   ```

   (Le `[semantic]` extra sera ajouté dans le pyproject au moment du commit.)

3. Lance le benchmark :

   ```bash
   python scripts/benchmark_sbert.py ~/Documents/programmation/ForgeCode
   ```

   → Note le temps d'encodage. Décide si un cache est nécessaire (mais ne l'implémente pas maintenant, c'est pour le chantier 7).

### Étape 2 — Coder SBERTRanker

Livrables :

- `core/context/ranking/sbert.py`
- Modif `ranking/factory.py` (brancher sbert)
- Modif `ranking/__init__.py` (export SBERTRanker)
- Modif `pyproject.toml` (extra `[semantic]`)
- `tests/core/test_context_ranking_sbert.py`

### Étape 3 — Tests, commit, push

```bash
pytest tests/core/test_context_ranking_sbert.py -v
pre-commit run --all-files
git add src/forgecode/core/context/ranking/ tests/core/test_context_ranking_sbert.py pyproject.toml
git commit -m "feat(context): SBERTRanker (semantic ranking via sentence-transformers)"
git push origin master
```

## Fichiers clés à fournir en début de nouveau chat

Pour reprendre efficacement, copier-coller :

1. `src/forgecode/core/context/ranking/base.py` (contrat FileRanker + FileReader)
2. `src/forgecode/core/context/ranking/bm25.py` (modèle de référence pour la structure)
3. `src/forgecode/core/context/ranking/factory.py` (à modifier)
4. `src/forgecode/core/context/summarizer/models.py` (ContextSummary)
5. `src/forgecode/core/context/summarizer/core.py` (ContextSummarizer)
6. `pyproject.toml`
7. `tests/core/test_context_ranking_bm25.py` (modèle pour les tests)

## Première phrase du nouveau chat

"Reprise Bloc 6 Chantier 5 ForgeCode. HEAD 8dc63f9, 2781 tests verts.
Je te fournis les fichiers clés (ranking/base, bm25, factory,
summarizer/models, summarizer/core, pyproject.toml, test_ranking_bm25).
Décisions actées : D-SBERT-1 à 7. Objectif : coder SBERTRanker + tests
+ commit + push. Un chantier = un commit atomique. Pre-commit 8/8."

## Points d'attention

- **Pas de cache** au chantier 5 (YAGNI) — mesure au chantier 7.
- **`summary`** est la clé : SBERT encode `summarizer.summarize(path, content).to_prompt()`, pas le contenu brut.
- **Test avec mock** : les tests ne doivent PAS charger le vrai modèle (90 MB + ~3s). Utiliser un mock de `SentenceTransformer` avec des embeddings déterministes (ex. hash → vecteur).
- **Skip si package absent** : `pytest.importorskip("sentence_transformers")` dans le module de test, sauf si tu veux tester le comportement d'absence (dans ce cas, monkeypatch).
