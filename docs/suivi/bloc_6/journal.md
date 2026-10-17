# Bloc 6 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 6 (Context Engine).

**Statut** : terminé (2026-10-17).
**Commits** : 8 (d1d1502 → 8d5dce4).

---

## Chronologie

| Date | Chantier | Statut | Commit |
|------|----------|--------|--------|
| 2026-10-15 | 1. Summarizer hybride | ✅ terminé | `d1d1502` |
| 2026-10-15 | 2. FileRanker Protocol + LexicalRanker | ✅ terminé | `71af31a` |
| 2026-10-15 | 3. LexicalRanker natif | fusionné dans 2 | — |
| 2026-10-15 | 4. BM25Ranker | ✅ terminé | `bd990e1` |
| 2026-10-15 | — Hook path header (bonus) | ✅ bonus | `8dc63f9` |
| 2026-10-15 | — Préparation chantier 5 | ✅ doc | `16f6eb2` |
| 2026-10-16 | 5. SBERTRanker + fix tree-sitter | ✅ terminé | `f81d0a6` |
| 2026-10-16 | 6. HybridRanker RRF | ✅ terminé | `16216f2` |
| 2026-10-17 | 7. Intégration ContextManager | ✅ terminé | `95426e5` |
| 2026-10-17 | 8. Documentation | ✅ terminé | commit doc final |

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
| D15 | `build_ranker(strategy: Literal[...])` — seul `lexical` au départ |
| D16 | Un seul fichier de test `test_context_ranking.py` (3 classes) |

#### D-Lexical-Bonus (héritage FileScorer)

`LexicalRanker` hérite du comportement de `FileScorer` : bonus
structurels (extension, profondeur) **inconditionnels**, indépendants
de la query. Un `.py` en surface a un score minimum de 1.6, même
sans match textuel. Comportement intentionnel (favoriser un contexte
non-vide), différent de la sémantique BM25 (pertinence pure).

**Résolu au chantier 6** : `LexicalRanker` reçoit un poids de 0.5
dans la fusion hybride par défaut (voir D-HYBRID-2a).

---

### Décisions chantier 4 — BM25Ranker

| # | Décision |
|---|----------|
| D17 | BM25 from scratch (pas `rank_bm25`), aucune dépendance externe |
| D18 | Tokenizer code-aware dédié (`tokenize_code`) |
| D19 | Reader injectable (`FileReader` Protocol) |
| D20 | Caps explicites : `max_file_bytes=500_000`, `max_files=10_000` |
| D21 | Pas de cache d'index (mesure au chantier 7) |
| D22 | `build_ranker("bm25", reader=...)` — reader requis |

#### D11 — Politique dépendances externes (bloc 6)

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
- SBERT (chantier 5) : `sentence-transformers` via extra `[semantic]`.

---

### Décisions chantier 5 — SBERTRanker

| # | Décision |
|---|----------|
| D23 | `sentence-transformers` via extra `[semantic]` |
| D24 | `ImportError` claire si absent — pas de fallback silencieux |
| D25 | Pas de cache interne — mesure faite (0.39s/200 fichiers) |
| D26 | Encoder le **summary** (via `ContextSummarizer`), pas le fichier brut |
| D27 | Similarité cosinus (query embedding vs summary embedding) |
| D28 | `build_ranker("sbert", reader=..., summarizer=...)` — dépendances explicites |
| D29 | Lazy loading du modèle (premier `rank()`, pas `__init__`) |
| D30 | `model_name` et `cache_folder` en config (`config/ranking.json`) |
| D31 | `available_models` = liste blanche (garde-fou) |
| D32 | `model_factory` injectable pour les tests (pas de GPU en CI) |

#### Justification D26 (encoder le summary)

`all-MiniLM-L6-v2` a une limite de 512 tokens ; la plupart des
fichiers source dépassent. Options :
- (a) tronquer → perte de la fin du fichier
- (b) chunker + moyenner → code plus complexe, moins interprétable
- (c) encoder le summary via `ContextSummarizer` (chantier 1)
  → ~200-500 tokens, coût 20× moindre, cohérent avec le reste

Choix : (c).

#### Benchmark SBERT (mesure D25)

Mesuré le 2026-10-16 sur PC fixe (Debian, torch 2.14.1 CUDA,
all-MiniLM-L6-v2), corpus ForgeCode (200 fichiers, 322 KB) :

| Métrique | Valeur |
|----------|--------|
| Chargement modèle | 2.31s (one-time par process) |
| Encodage cold (200 fichiers) | 0.39s |
| Encodage recompute | 0.28s |
| Par fichier | ~2 ms |

**Décision** : pas de cache interne (D25). L'encodage est
négligeable (0.39s pour 200 fichiers) comparé au chargement du
modèle (2.31s, une fois).

**Revisit si** :
- `rank()` est appelé plusieurs fois par requête → mesure
- corpus > 5000 fichiers → ~10s d'encodage
- profiling révèle un goulot

**Note** : mesure GPU. Sur CPU pur, l'encodage serait ~10-30×
plus lent.

---

### Décisions chantier 6 — HybridRanker RRF

| # | Décision |
|---|----------|
| D33 | `strategies` configurable (défaut : `["bm25", "sbert"]`) |
| D34 | RRF **pondéré** (pas équipondéré) |
| D35 | `weights` par défaut : `{"lexical": 0.5, "bm25": 1.0, "sbert": 1.0}` |
| D36 | `hybrid.alpha` remplacé par `hybrid.weights` (dict) |
| D37 | Erreurs des sous-rankers propagées (pas de fallback silencieux) |
| D38 | `ranker_factory` injectable pour les tests |
| D39 | `k = 60` (constante RRF, non configurable) |

#### D-HYBRID-2a — Lexical sous-pondéré par défaut

`LexicalRanker` a un poids de 0.5 (vs 1.0 pour bm25/sbert) dans la
fusion hybride par défaut. Raison : ses bonus structurels
inconditionnels polluent la fusion. Le poids est
**normalisé à l'usage** (`weight / total_weight`), donc un
utilisateur qui met `weights: {"lexical": 1.0, ...}` obtient
l'équipondération.

#### D-HYBRID-4 — Inversion de dépendance

`hybrid.py` expose uniquement l'interface `RankerFactory` (type
`Callable[[str], FileRanker]`). C'est `factory.py` qui fournit la
factory concrète via `_make_hybrid_sub_factory`.

**Raison** : évite le cycle d'import `factory → hybrid → factory`.
Pylint détecte le cycle même avec un import local dans une
méthode. L'inversion de dépendance résout le problème **et**
améliore l'architecture : `hybrid.py` devient indépendant des
stratégies concrètes.

---

### Décisions chantier 7 — Intégration ContextManager

| # | Décision |
|---|----------|
| D40 | `ContextManager.__init__` accepte `strategy`, `ranking_config`, `summarizer` (tous optionnels) |
| D41 | Migration directe vers `build_ranker()`, pas de double chemin |
| D42 | Migration vers `builder.build_bundle()` |
| D43 | `summarizer=None` → `ContextSummarizer()` par défaut |
| D44 | `config/ranking.json.strategy = "hybrid"` (nouveau défaut) |
| D45 | `FileScorer` **non déprécié** (utilisé par `LexicalRanker`) |
| D46 | `ranking_config` injectable pour les tests |
| D47 | Fallback gracieux `hybrid → bm25 → lexical` avec WARNING |
| D48 | `is_summarized` ajouté aux dicts retournés par `build_context` |

#### D-CTX-9 — Asymétrie délibérée strict/résilient

`build_ranker()` (bas niveau) est **strict** : si l'appelant
demande `hybrid`, il obtient `hybrid` ou une erreur. Pas de
fallback.

`ContextManager` (haut niveau, runtime) est **résilient** : si la
stratégie configurée échoue, il retombe sur `bm25` puis
`lexical`, avec un WARNING unique au démarrage.

**Raison** : `ContextManager` est appelé à chaque requête, dans
l'orchestrateur, dans chaque agent. Crasher parce qu'une
dépendance optionnelle manque casserait toute l'app. Dégarder
la qualité du ranking avec un warning est le bon comportement à
ce niveau.

#### D-CTX-10 — `test_patch_pipeline.py` utilise `strategy="lexical"`

Le test E2E de patch pipeline ne teste pas le ranking. Il utilise
explicitement `strategy="lexical"` pour rester déterministe et
rapide (pas de dépendance à SBERT).

---

### D-TreeSitter (bloc 6 → bloc suivant)

**Problème** : `tree-sitter-languages 1.10.2` (dernière version,
publiée en 2022, repo archivé) est incompatible avec
`tree-sitter >= 0.22`. Le parser `get_parser()` lève
`TypeError: __init__() takes exactly 1 argument`.

**Contournement immédiat (bloc 6)** : pin `tree-sitter>=0.21.3,<0.22`
dans `pyproject.toml`. Fixé au commit `f81d0a6`.

**Vrai fix (appliqué le 2026-10-17, commit `e1a8e1b`)** :
migration vers `tree-sitter>=0.23` + `tree-sitter-python>=0.23`
(paquets officiels maintenus) et adaptation de `LanguageRegistry`
à la nouvelle API (`Language(grammar.language())` + `Parser(language)`).
Le pin `<0.22` est supprimé.

**Impact final** : les 12 tests AST qui échouaient sur
tree-sitter 0.26.0 passent désormais. Aucune régression sur les
2838 tests. **Dette fermée.**

---

### D-DOC-LANG — Langue de la documentation

Toute la documentation utilisateur (`docs/CONTEXT.md`,
`docs/suivi/**/*.md`, `docs/ROADMAP.md`, `docs/CHANGELOG.md`) est
rédigée en **français**.

Les docstrings Python restent en **anglais** (convention du projet,
PyPI-friendly).

Migration éventuelle vers l'anglais : au moment d'une publication
publique (bloc 24 Packaging).

---

## Blocages rencontrés

1. **`tree-sitter` incompatible** (chantier 5 → 6) : résolu par pin
   `<0.22`. Voir D-TreeSitter.

2. **Cycle d'import `factory ↔ hybrid`** (chantier 6) : Pylint
   détectait un cycle malgré l'import local dans une méthode.
   Résolu par inversion de dépendance (`hybrid.py` ne connaît plus
   `factory.py`). Voir D-HYBRID-4.

3. **`MemoryError` sur inputs pathologiques** (chantier 1) : résolu
   par cap à 500 KB dans `ast_extractor`. Voir D7.

---

## Métriques finales

| Métrique | Valeur |
|----------|--------|
| **Durée totale** | ~22h (8 chantiers + hook bonus) |
| **Commits** | 9 (d1d1502, 71af31a, bd990e1, 8dc63f9, 16f6eb2, f81d0a6, 16216f2, 95426e5, + doc final) |
| **Tests avant bloc 6** | 2642 |
| **Tests après bloc 6** | 2838+ (+196) |
| **Fichiers créés** | summarizer/ (5), ranking/ (9), config/ranking.json, tests (6+) |
| **LOC src ajoutées** | ~2500 |
| **LOC tests ajoutées** | ~1800 |
| **Fichiers > 500 LOC** | 0 |
| **Pylint** | 10/10 |
| **Pyright** | 0 erreur |
| **Xenon** | 0 bloc C |

---

## Leçons apprises

### Sur la méthode

1. **Un chantier = un commit atomique.** Validé sur 8 chantiers.
   L'historique est lisible et chaque commit est réversible.

2. **Mesurer avant d'optimiser.** Le benchmark SBERT (0.39s/200
   fichiers) a évité un cache prématuré. YAGNI (D25).

3. **Poser les questions de design avant de coder.** Les décisions
   D-HYBRID-2 (RRF pondéré) et D-CTX-9 (fallback asymétrique) ont
   émergé de discussions avant tout code.

4. **Tester en isolation.** Les `*_factory` injectables (modèle
   SBERT, ranker, summarizer) permettent des tests rapides (<100ms)
   sans GPU ni téléchargement.

### Sur les dépendances

5. **Inverser la dépendance plutôt que masquer un cycle.** Pylint
   analyse statiquement, un import local ne trompe pas l'analyseur.
   D-HYBRID-4.

6. **Pinner les dépendances abandonnées.** `tree-sitter-languages`
   est archivé depuis 2022. Pin `<0.22` documenté, migration
   planifiée.

7. **Déclarer les extras par cas d'usage.** `[ollama]`,
   `[llama-cpp]`, `[semantic]`, `[dev]`. Un utilisateur qui n'a
   pas besoin de SBERT n'installe pas 500 MB de modèles.

### Sur le code

8. **Ne jamais faire confiance à un test qu'on n'a pas exécuté
   mentalement.** Plusieurs bugs de test ont été causés par des
   assertions mal anticipées (`_EXECUTOR`, `test_version_number`,
   `test_ties_broken_by_path_ascending`).

9. **`Protocol` > ABC** pour le typage structurel (D9). Zéro
   héritage requis, `runtime_checkable` pour les `isinstance`.

10. **Fallback gracieux en haut, strict en bas** (D-CTX-9).
    L'infrastructure runtime doit être résiliente ; les builders
    bas niveau doivent être prévisibles.
