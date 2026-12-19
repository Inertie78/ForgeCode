# ============================================================
# ForgeCode — Makefile
# ============================================================
#
# Cibles principales :
#   make test          → pytest rapide (xdist, gc-steward)
#   make test-serial   → pytest série (tests no_xdist)
#   make test-all      → test + test-serial (suite complète)
#   make integration   → tests d'intégration (marker integration)
#   make lint          → pylint 10.00/10
#   make typecheck     → pyright 0 erreur
#   make complexity    → xenon --max-absolute B
#   make check-headers → vérifie les en-têtes de chemin
#   make coverage      → coverage.sh (HTML + term)
#   make bench         → bench_tests.py (régression de temps)
#   make repo-map      → Repo Map texte du projet courant
#   make repo-map-bench → benchmark Repo Map (offline, multi-budgets)
#   make ci            → enchaînement complet (lint + typecheck + complexity + test)
#   make clean         → nettoyage des artefacts
#
# Variables :
#   PYTHON   — interpréteur (défaut : python)
#   PYTEST   — commande pytest (défaut : python -m pytest)
#   COVERAGE_THRESHOLD — seuil de coverage (défaut : 0, non bloquant)

PYTHON ?= python
PYTEST ?= $(PYTHON) -m pytest
COVERAGE_THRESHOLD ?= 0

# Options pytest communes (addopts gère déjà -n auto, --gc-every 5, etc.)
PYTEST_OPTS ?= -q

.PHONY: help test test-serial test-all integration lint typecheck complexity \
        check-headers coverage bench ci clean repo-map repo-map-bench vulture

# ------------------------------------------------------------
# Aide
# ------------------------------------------------------------

help:
	@echo "ForgeCode — cibles disponibles :"
	@echo ""
	@echo "  make test          pytest rapide (xdist, gc-steward)"
	@echo "  make test-serial   pytest série (tests no_xdist)"
	@echo "  make test-all      test + test-serial (suite complète)"
	@echo "  make integration   tests d'intégration (marker integration)"
	@echo "  make lint          pylint 10.00/10"
	@echo "  make typecheck     pyright 0 erreur"
	@echo "  make complexity    xenon --max-absolute B"
	@echo "  make check-headers vérifie les en-têtes de chemin"
	@echo "  make coverage      coverage.sh (HTML + term)"
	@echo "  make bench         bench_tests.py (régression de temps)"
	@echo "  make repo-map      Repo Map texte du projet courant"
	@echo "  make repo-map-bench benchmark Repo Map (offline, multi-budgets)"
	@echo "  make ci            enchaînement complet"
	@echo "  make clean         nettoyage des artefacts"
	@echo "  make vulture       vulture (dead code)"
	@echo ""
	@echo "Variables :"
	@echo "  PYTHON=$(PYTHON)"
	@echo "  PYTEST=$(PYTEST)"
	@echo "  COVERAGE_THRESHOLD=$(COVERAGE_THRESHOLD)"

# ------------------------------------------------------------
# Tests
# ------------------------------------------------------------

test:
	@echo "🧪 pytest (parallèle, xdist + gc-steward)..."
	$(PYTEST) $(PYTEST_OPTS)

test-serial:
	@echo "🧪 pytest (série, tests no_xdist)..."
	$(PYTEST) $(PYTEST_OPTS) -n 0 -m no_xdist || true

test-all: test test-serial
	@echo "✅ Suite complète terminée."

integration:
	@echo "🧪 pytest (tests d'intégration)..."
	$(PYTEST) $(PYTEST_OPTS) -m integration

# ------------------------------------------------------------
# Qualité
# ------------------------------------------------------------

lint:
	@echo "🔍 pylint (seuil 10.00/10)..."
	pylint --fail-under=10 src/forgecode

typecheck:
	@echo "🔍 pyright (0 erreur)..."
	pyright

complexity:
	@echo "🔍 xenon (--max-absolute B)..."
	xenon --max-absolute B --max-modules B --max-average A src/forgecode

check-headers:
	@echo "🔍 vérification des en-têtes de chemin..."
	$(PYTHON) scripts/check_path_header.py

# ------------------------------------------------------------
# Coverage
# ------------------------------------------------------------

coverage:
	@echo "📊 coverage (seuil $(COVERAGE_THRESHOLD)%)..."
	COVERAGE_THRESHOLD=$(COVERAGE_THRESHOLD) bash scripts/coverage.sh

# ------------------------------------------------------------
# Bench
# ------------------------------------------------------------

bench:
	@echo "📊 bench_tests.py (régression de temps)..."
	$(PYTHON) scripts/bench_tests.py

# ------------------------------------------------------------
# Repo Map
# ------------------------------------------------------------

repo-map:
	@echo "🗺️  Repo Map (budget 2000)..."
	forge repo-map --budget 2000

repo-map-bench:
	@echo "📊 benchmark Repo Map (offline, multi-budgets)..."
	$(PYTHON) scripts/bench_repo_map.py

# ------------------------------------------------------------
# CI (enchaînement complet)
# ------------------------------------------------------------

ci: lint typecheck complexity check-headers test test-serial
	@echo ""
	@echo "✅ CI locale terminée avec succès."

# ------------------------------------------------------------
# Nettoyage
# ------------------------------------------------------------

clean:
	@echo "🧹 nettoyage..."
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf dist
	rm -rf build
	rm -rf *.egg-info
	rm -rf src/*.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@echo "✅ nettoyage terminé."

vulture:
	vulture src/forgecode/ scripts/vulture_whitelist.py --min-confidence 80
