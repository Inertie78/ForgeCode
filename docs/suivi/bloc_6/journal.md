# Bloc 6 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 6.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-10-15 | 1. Summarizer | ✅ terminé | Commit d1d1502 |
| 2026-10-15 | 2. FileRanker Protocol + LexicalRanker | ✅ terminé | Commit à venir |
| — | 3. LexicalRanker natif | fusionné dans 2 | Package `ranking/` livré |
| — | 4. BM25Ranker | à démarrer | — |
| — | 5. SBERTRanker | à démarrer | — |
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

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | ~4h (chantier 1) + ~3h (chantier 2) |
| LOC ajoutées | +1267 (chantier 1) + ~350 (chantier 2) |
| Tests ajoutés | +38 (chantier 1) + 22 (chantier 2) |
| Commits | 1 (d1d1502) + 1 à venir (chantier 2) |
