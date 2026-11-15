# TESTING.md — Stratégie de test ForgeCode

Ce document décrit la stratégie de test du projet, les commandes
disponibles et les conventions à respecter.

## Vue d'ensemble

| Type | Marqueur | Exécution | Dépendances |
|------|----------|-----------|-------------|
| Unitaire | (aucun) | `make test` | Aucune (extras optionnels) |
| Intégration | `integration` | `make integration` | Extras (`semantic`, `gpu`, etc.) |
| Série | `no_xdist` | `make test-serial` | Aucune |
| E2E | (aucun) | inclus dans `make test` | Aucune |

## Commandes

### Tests rapides (développement)

    make test
    # ou
    pytest -q

- Utilise `pytest-xdist` (`-n auto`) pour distribuer les tests dans
  plusieurs processus.
- Utilise `pytest-gc-steward` (`--gc-every 5`) pour libérer les
  références circulaires des mocks (anti-OOM).
- Exclut les tests `integration` (marqueur `-m 'not integration'`).

### Tests série (no_xdist)

    make test-serial
    # ou
    pytest -q -n 0

- Exécute les tests marqués `no_xdist` (rlimit, fork, signaux).
- Ne peut pas tourner en parallèle (xdist tuerait le worker).

### Suite complète

    make test-all
    # ou
    pytest -q && pytest -q -n 0

- `make test` + `make test-serial`.

### Tests d'intégration

    make integration
    # ou
    pytest -q -m integration

- Tests qui nécessitent des extras (`semantic`, `gpu`, `vector`).
- Exclus par défaut (marqueur `integration`).

### Qualité

    make lint         # pylint 10.00/10
    make typecheck    # pyright 0 erreur
    make complexity   # xenon --max-absolute B
    make check-headers # en-têtes de chemin

### Coverage

    make coverage
    # ou
    COVERAGE_THRESHOLD=80 bash scripts/coverage.sh

- `COVERAGE_THRESHOLD` : seuil de coverage (défaut : 0, non bloquant).
- Génère `htmlcov/index.html` (rapport HTML).

### Bench

    make bench
    # ou
    python scripts/bench_tests.py

- Mesure le temps d'exécution de la suite.
- Détecte les régressions (> 20% vs médiane des 5 derniers runs).
- Enregistre l'historique dans `scripts/bench_history.json`.

### CI locale

    make ci

- Enchaîne : `lint` → `typecheck` → `complexity` → `check-headers` → `test` → `test-serial`.
- Équivalent de la CI GitHub Actions.

## Marqueurs

### `integration`

Tests qui nécessitent des extras non installés par défaut :

    import pytest

    pytestmark = pytest.mark.integration


    def test_sbert_ranking():
        ...

- Exclus par défaut (`-m 'not integration'` dans `addopts`).
- Exécutés avec `pytest -m integration`.

### `no_xdist`

Tests incompatibles avec xdist (rlimit, fork, signaux globaux) :

    import pytest


    @pytest.mark.no_xdist
    def test_apply_limits():
        ...

- Skippés en xdist (via `tests/sandbox/conftest.py`).
- Exécutés en série (`pytest -n 0`).

## Prérequis par type de test

| Type | Extras requis | Comportement si absent |
|------|---------------|------------------------|
| Unitaire | Aucun | Tous les tests tournent |
| SBERT/embedding | `semantic` | `pytest.importorskip()` skip le fichier |
| Torch/GPU | `gpu` | `pytest.importorskip()` skip le fichier |
| Ollama | `ollama` | `pytest.importorskip()` skip le fichier |
| ChromaDB | `vector` | `pytest.importorskip()` skip le fichier |

## Configuration pytest

Voir `pyproject.toml`, section `[tool.pytest.ini_options]` :

    addopts = """
    -m 'not integration'
    --timeout=30
    --timeout-method=thread
    -n auto
    --gc-every 5
    """

- `-m 'not integration'` : exclut les tests d'intégration.
- `--timeout=30` : timeout par test (30s).
- `--timeout-method=thread` : méthode de timeout (thread).
- `-n auto` : xdist, un worker par cœur.
- `--gc-every 5` : gc.collect() tous les 5 tests (anti-OOM).

## Diagnostic

### Voir les tests collectés

    pytest --collect-only -q

### Voir les tests lents

    pytest -q --durations=10

### Voir les workers xdist

    pytest -q -n auto -v

### Diagnostic mémoire

    pytest -q --gc-report gc.json
    # puis analyser gc.json

### Voir le RSS des workers

    pytest -q -n auto --gc-report gc.json 2>&1 | tail -20

## Structure des tests

    tests/
    ├── agents/           # Agents (orchestrator, specialized)
    ├── ast/              # AST (edit, insert, delete, rename)
    ├── benchmarks/       # Benchmarks (agentic, ranking)
    ├── cli/              # CLI (Typer)
    ├── core/             # Core (context, embedding, ranking)
    ├── e2e/              # E2E (scénarios complets)
    ├── memory/           # Mémoire long-terme
    ├── models/           # Modèles LLM (llama_cpp, ollama)
    ├── orchestrator/     # Orchestrateur
    ├── sandbox/          # Sandbox (permissions, process_limits)
    └── tools/            # Outils (fichiers, AST, patch)

## Conventions

### `pytest.importorskip()`

Pour les fichiers qui dépendent d'un extra :

    import pytest

    pytest.importorskip("sentence_transformers")

    from forgecode.core.embedding import SentenceEmbedder

- Le fichier entier est skippé si l'extra est absent.
- **Doit être placé avant les imports de production.**

### Fixtures

Les fixtures partagées sont dans `tests/conftest.py` :
- `ctx` : `AgentContext` avec `tmp_path`.
- `tool_registry` : `ToolRegistry` avec `ctx`.
- `orch` : `AgentOrchestrator` avec `DummyLLM`.

### Mocks

- Utilisez `MagicMock`/`AsyncMock` pour les dépendances externes.
- `gc.collect()` est forcé tous les 5 tests (`--gc-every 5`).
- Ne pas créer de mocks dans les fixtures `session` (accumulation).

## Dépannage

### `MemoryError` en local

- Vérifiez que `--gc-every 5` est dans `addopts`.
- Réduisez `-n auto` à `-n 4` ou `-n 2`.
- Utilisez `pytest -q --gc-report gc.json` pour identifier la fuite.

### Worker crash (`node down`)

- Vérifiez que le test est marqué `no_xdist`.
- Vérifiez `tests/sandbox/conftest.py` (skip par répertoire).
- Utilisez `pytest -q -n 0` pour exécuter en série.

### Tests skippés en CI

- Vérifiez `pytest.importorskip()` dans le fichier.
- Vérifiez que l'extra n'est pas installé en CI (`dev` only).
- Vérifiez que le test n'est pas marqué `integration`.

## Références

- `docs/QUALITY.md` : politique de qualité (pylint, xenon).
- `pyproject.toml` : configuration pytest, coverage, pylint, pyright.
- `scripts/coverage.sh` : script de coverage.
- `scripts/bench_tests.py` : benchmark de régression de temps.
- `scripts/check_path_header.py` : vérification des en-têtes.
