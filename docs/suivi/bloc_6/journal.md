# Bloc 6 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 6.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-10-15 | 1. Summarizer | ✅ terminé | Commit d1d1502 |
| 2026-10-15 | 2. FileRanker Protocol + LexicalRanker | ✅ terminé | Commit 71af31a |
| 2026-10-15 | 3. LexicalRanker natif | fusionné dans 2 | Package `ranking/` livré |
| 2026-10-15 | 4. BM25Ranker | ✅ terminé | Commit bd990e1 |
| 2026-10-15 | — Hook path header | ✅ bonus | Commit 8dc63f9 |
| 2026-10-15 | 5. SBERTRanker | 🚧 préparation faite | Code demain (PC fixe) |
| — | 6. HybridRanker RRF | à démarrer | Note ouverte : pondération ? |
| — | 7. Intégration ContextManager | à démarrer | — |
| — | 8. Documentation | à démarrer | — |

---

## Décisions prises en cours de route

### Décisions chantier 1 — Summarizer hybride

#### D6 — Package split du summarizer
Le summarizer a été splitté en 4 modules (`models`, `ast_extractor`,
`regex_extractor`, `core`) + `__init__.py`. Raison : le module
monolithique dépassait les 500 LOC (contrainte projet), et mélangeait
4 responsabilités (data model, extraction AST, extraction regex,
orchestration). Le split est invisible pour les appelants
(ré-export depuis `__init__.py`).

#### D7 — Cap AST à 500 KB
`ast.parse` sur un input pathologique (ex. 200 KB de tokens
whitespace-séparés) peut exploser en mémoire avant que Python
puisse réagir. Au-delà de 500 KB, on skip l'AST et on va
directement au regex. `MemoryError` est catché sous le cap, en
complément.

#### D8 — Rendu manuel des signatures
`ast.unparse` sur un `FunctionDef` synthétique est peu fiable en
3.11 (metadata manquante). Rendu manuel via 4 helpers
(`_render_positional_args`, `_render_varargs`, `_render_kwonly_args`,
`_render_kwargs`). Verbose mais portable et testable.

---

### Décisions chantier 2 — FileRanker Protocol + LexicalRanker

| # | Décision |
|---|----------|
| D9 | `FileRanker` = `Protocol` (typing structurel, pas d'ABC) |
| D10 | Interface sync (cohérent avec FileScorer / ContextBuilder) |
| D11 | `rank(files, root, query) -> list[tuple[str, float]]` |
| D12 | Sortie triée desc par score, puis asc par path (déterminisme strict) |
| D13 | Score strictement > 0 garanti |
| D14 | `LexicalRanker` wrap `FileScorer` (composition, pas de réécriture) |
| D15 | `build_ranker(strategy: Literal[...])` — seul `lexical` implémenté |
| D16 | Un seul fichier de test `test_context_ranking.py` (3 classes) |

#### D-Lexical-Bonus (héritage FileScorer)

`LexicalRanker` hérite du comportement de `FileScorer` : bonus
structurels (extension, profondeur) **inconditionnels**, indépendants
de la query. Un `.py` en surface a un score minimum de 1.6, même sans
match textuel. Comportement intentionnel (favoriser un contexte
non-vide), différent de la sémantique BM25 (pertinence pure).
Voir « Note ouverte pour le chantier 6 » ci-dessous.

---

### Note ouverte pour le chantier 6 (HybridRanker RRF)

**Contexte** : `LexicalRanker` applique des bonus structurels
inconditionnels (+1.0 pour `.py`, +0.6 pour la profondeur 0), donc
un fichier `.py` en surface obtient un score minimum de 1.6 **même
sans aucun match textuel** sur la query. Conséquence : sur une
query donnée, `LexicalRanker` retourne beaucoup de fichiers peu
pertinents (rappel élevé, précision faible).

**À l'inverse**, `BM25Ranker` (chantier 4) ne donnera de score
qu'aux documents contenant les mots de la query → précision
élevée, rappel plus faible.

**Question à trancher au chantier 6** : quand `HybridRanker` fusionnera
les deux via RRF, est-ce que les faux positifs de `LexicalRanker`
vont remonter en tête ? Si oui, il faudra pondérer les rankers
(`hybrid_alpha`) plutôt que d'utiliser RRF pur.

**Décision reportée** : on commence par RRF pur (équipondéré), on
mesure sur des cas réels, on pondère **seulement si** les mesures
montrent que Lexical pollue. Pas d'optimisation à l'aveugle.

---

### D11 — Politique dépendances externes (bloc 6)

Toute dépendance externe future doit être :
- installable une fois (`pip install forgecode[extra]`)
- purement locale à l'exécution (aucun appel réseau au runtime)
- documentée dans `pyproject.toml` avec son extra dédié

Le téléchargement one-time au premier usage (encodings tiktoken,
modèles SBERT/LLM) est accepté, à condition qu'un fallback existe
si l'artefact est absent. Le cas échéant, la décision est prise
au cas par cas par chantier, pas par principe.

Cas explicitement tranchés :
- BM25 (chantier 4) : from scratch, aucune dépendance ajoutée.
  Justification : cohérence de design (tous les rankers sous
  contrôle) + tunabilité future (BM25+, tokenizer custom).
- SBERT (chantier 5) : décision reportée au chantier 5.

---
### Décisions chantier 5 — SBERTRanker

| # | Décision |
|---|----------|
| D17 | `sentence-transformers` via extra `[semantic]` |
| D18 | `ImportError` si absent — pas de fallback silencieux |
| D19 | Pas de cache au chantier 5 — mesure reportée chantier 7 |
| D20 | Encoder le **summary** (via `ContextSummarizer`), pas le fichier brut |
| D21 | `SBERTRanker(reader, summarizer, model_name="all-MiniLM-L6-v2")` |
| D22 | Similarité cosinus (query embedding vs summary embedding) |
| D23 | `build_ranker("sbert", reader=..., summarizer=...)` — dépendances explicites |

#### Justification D20 (encoder le summary)

`all-MiniLM-L6-v2` a une limite de 512 tokens ; la plupart des
fichiers source dépassent. Options :
- (a) tronquer → perte de la fin du fichier
- (b) chunker + moyenner → code plus complexe, moins interprétable
- (c) encoder le summary via `ContextSummarizer` (chantier 1)
  → ~200-500 tokens, coût 20× moindre, cohérent avec le reste

Choix : (c).

#### Mesure de performance (chantier 7)

Avant de décider d'un cache (D19), lancer sur le PC fixe :

```bash
python scripts/benchmark_sbert.py ~/Documents/programmation/ForgeCode
```

Le script mesure : temps de chargement modèle, temps d'encodage
cold/recompute, taille du corpus. Il donne une recommandation
automatique sur l'opportunité d'un cache. La décision finale
est reportée au chantier 7, après cette mesure.

---

## D-SBERT

#### Benchmark SBERT (mesure D-SBERT-3)

Mesuré le 2026-10-16 sur PC fixe (Debian, torch 2.14.1 CUDA,
all-MiniLM-L6-v2), corpus ForgeCode (200 fichiers, 322 KB) :

| Métrique | Valeur |
|----------|--------|
| Chargement modèle | 2.31s (one-time par process) |
| Encodage cold (200 fichiers) | 0.39s |
| Encodage recompute | 0.28s |
| Par fichier | ~2 ms |

**Décision** : pas de cache au chantier 5. L'encodage est
négligeable (0.39s pour 200 fichiers) comparé au chargement
du modèle (2.31s, une fois).

**Revisit au chantier 7** si :
- rank() est appelé plusieurs fois par requête → mesure
- corpus > 5000 fichiers → ~10s d'encodage
- profiling révèle un goulot

**Note** : mesure GPU. Sur CPU pur, l'encodage serait ~10-30×
plus lent (à mesurer plus tard si portable utilisé en prod).

---

### D-TreeSitter (bloc 6 → bloc suivant)

**Problème** : `tree-sitter-languages 1.10.2` (dernière version, publiée
en 2022) est incompatible avec `tree-sitter >= 0.22`. Le parser
`get_parser()` lève `TypeError: __init__() takes exactly 1 argument`.

**Contournement immédiat (bloc 6)** : pin `tree-sitter<0.22` dans
`pyproject.toml`.

**Vrai fix (bloc ultérieur)** : migrer vers les paquets officiels
maintenus (`tree-sitter-python`, `tree-sitter-javascript`,
`tree-sitter-typescript`) et adapter `LanguageRegistry`.

**Impact** : 12 tests AST échouent sur cette machine avec
tree-sitter 0.26.0. Aucun impact sur le contexte, le ranking,
le summarizer.

---

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | ~10h (chantiers 1+2+4 + hook) |
| LOC ajoutées | +1267 (ch.1) + ~350 (ch.2) + ~310 (ch.4) + ~120 (hook) |
| Tests ajoutés | +38 (ch.1) + 22 (ch.2) + 101 (ch.4) |
| Commits | d1d1502, 71af31a, bd990e1, 8dc63f9 |
