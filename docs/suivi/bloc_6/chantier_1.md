# Bloc 6 — Chantier 1 : Summarizer hybride

**Statut** : à démarrer
**Durée estimée** : 4h
**Dépendances** : aucune (démarrage du bloc 6)

---

## Objectif

Créer `core/context/summarizer.py` (actuellement vide) et brancher
le summarizer dans `ContextBuilder` pour que les fichiers trop gros
soient résumés au lieu d'être droppés.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `ContextSummary` = `@dataclass(frozen=True, slots=True)` |
| 2 | Timeout LLM = 5s configurable via `SummarizerConfig` |
| 3 | `is_summarized: bool` dans `ContextFile` |
| 4 | Fallback regex si AST échoue |
| 5 | Hook LLM optionnel (`summarizer_fn`) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/context/summarizer.py`**

Contenu :

- `ContextSummary` : dataclass frozen avec `slots=True`
  - champs : `path`, `imports`, `classes`, `functions`, `module_doc`,
    `is_llm_generated`
- `SummarizerConfig` : dataclass avec `timeout_s: float = 5.0`,
  `use_llm: bool = False`
- `ContextSummarizer` : classe principale
  - `__init__(config, summarizer_fn=None)`
  - `summarize(path: str, content: str) -> ContextSummary`
  - extraction AST : imports, classes (nom + signatures méthodes),
    fonctions (nom + signature), docstring module
  - hook LLM optionnel : si `summarizer_fn` fourni et `use_llm=True`,
    appel LLM avec timeout
  - fallback regex si AST échoue (SyntaxError)
  - fallback vide si tout échoue (jamais de drop)

**`tests/core/test_context_summarizer.py`**

Tests :

- summarizer sur fichier Python simple
- extraction imports
- extraction classes + méthodes
- extraction fonctions + signatures
- extraction docstring module
- fallback regex sur fichier non-Python
- fallback vide sur fichier binaire
- hook LLM appelé si fourni
- timeout LLM respecté
- fallback déterministe si LLM échoue
- `ContextSummary` immuable

### Fichiers à modifier

**`src/forgecode/core/context/context_builder.py`**

- `ContextFile` : ajout champ `is_summarized: bool = False`
- `ContextBuilder.__init__` : accepte
  `summarizer: ContextSummarizer | None = None`
- `ContextBuilder.build_bundle` :
  - si fichier ne rentre pas dans le budget :
    - si `summarizer` fourni, résumer, tenter d'inclure le résumé
    - si résumé rentre, ajouter à `files` avec `is_summarized=True`,
      ajouter à `summarized`
    - si résumé ne rentre pas, drop classique
  - si pas de `summarizer`, drop classique (comportement actuel)

**`src/forgecode/core/context/__init__.py`**

- exporter `ContextSummarizer`, `ContextSummary`, `SummarizerConfig`

**`tests/core/test_context_builder_bundle.py`**

Ajouter tests :

- fichier trop gros + summarizer fourni, `summarized` non vide
- fichier trop gros + pas de summarizer, `dropped` non vide
- `is_summarized=True` sur les fichiers résumés
- invariant : `included ∪ dropped ∪ summarized` = candidats non vides

---

## Fichiers dont j'ai besoin (inputs)

Copier-coller exact de :

1. `src/forgecode/core/context/context_builder.py`
2. `src/forgecode/core/context/__init__.py`
3. `src/forgecode/core/context/tokenizer.py`
4. `src/forgecode/core/logger.py`
5. `tests/core/test_context_builder_bundle.py`

---

## Commit cible

```
feat(context): summarizer hybride + branchement dans ContextBuilder
```

---

## Critères de validation

- [ ] `summarizer.py` créé (~150-250 LOC)
- [ ] `ContextSummary` frozen + slots
- [ ] Extraction AST : imports, classes, fonctions, docstring
- [ ] Fallback regex si AST échoue
- [ ] Hook LLM optionnel
- [ ] `is_summarized` dans `ContextFile`
- [ ] `ContextBuilder` route gros fichiers vers `summarized`
- [ ] Tests passent (nouveaux + existants)
- [ ] Pylint 10/10, Pyright 0, Xenon 0 bloc C
- [ ] Pre-commit 7/7
- [ ] Aucune régression sur les 2642 tests

---

## Journal

### Décisions prises pendant le chantier

(vide)

### Blocages rencontrés

(vide)

### Notes

(vide)
