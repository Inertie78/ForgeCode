# ============================================
# ForgeCode - Makefile
# ============================================

DOCKER_COMPOSE := docker-compose.yml
PYTHON := python3

SRC := src/forgecode/core src/forgecode/agents src/forgecode/tools src/forgecode/sandbox src/forgecode/utils src/forgecode/models src/forgecode/memory src/forgecode/languages src/forgecode/benchmarks src/forgecode/chat
EXCLUDES := vendor,node_modules,.venv,.old

XENON := xenon
RADON := radon
PYLINT := pylint
PYTEST := pytest

TEST_RUNNER := ./scripts/run_tests.sh
AUTOMATED_TEST := scripts/test_forgecode_automated.py

# ============================================
# ENVIRONMENT
# ============================================
# ENVIRONMENT détermine quel .env est chargé :
#   - test   → .env.test    (LOG_LEVEL=WARNING)
#   - dev    → .env.dev     (LOG_LEVEL=INFO)
#   - debug  → .env.debug   (LOG_LEVEL=DEBUG, verbeux)
#   - prod   → .env.prod    (LOG_LEVEL=INFO)
#
# Les cibles de test forcent ENVIRONMENT=test.
# Surchargeable : ENVIRONMENT=debug make test-automated
TEST_ENV := ENVIRONMENT=test

# ============================================
# OLLAMA SAFETY
# ============================================
OLLAMA_ENV := \
	OLLAMA_MAX_LOADED_MODELS=1 \
	OLLAMA_NUM_PARALLEL=1 \
	OLLAMA_KEEP_ALIVE=60s

AUTOMATED_TIMEOUT := 3600


# ============================================
# PHONY TARGETS
# ============================================

.PHONY: \
	up down restart logs logs-ollama logs-vllm health \
	ollama-pull ollama-list \
	run cli \
	test test-automated test-automated-verbose test-report \
	test-filesystem test-ast test-patch test-project test-shell \
	test-web test-git test-autonomous test-system test-slash \
	test-full \
	quality complexity maintainability size lint \
	clean clean-docker clean-workspace reset compile config


# ============================================
# APPLICATION
# ============================================

run:
	@echo "🚀 Lancement de ForgeCode (ENVIRONMENT=$(or $(ENVIRONMENT),dev))..."
	$(PYTHON) main.py

cli: run


# ============================================
# CONFIG INSPECTION
# ============================================

config:
	@echo "🔧 Configuration effective :"
	@$(PYTHON) -c "from core.config import get_settings; \
		s = get_settings(); \
		print(f'  environment  = {s.environment}'); \
		print(f'  debug        = {s.debug}'); \
		print(f'  log_level    = {s.log_level}'); \
		print(f'  default_model= {s.default_model}'); \
		print(f'  workspace    = {s.workspace_dir}')"


# ============================================
# DOCKER SERVICES
# ============================================

up:
	@echo "🚀 Lancement des services Docker (Ollama + vLLM)..."
	docker compose -f $(DOCKER_COMPOSE) up -d

down:
	@echo "🛑 Arrêt des services Docker..."
	docker compose -f $(DOCKER_COMPOSE) down

restart:
	@echo "🔄 Redémarrage des services Docker..."
	docker compose -f $(DOCKER_COMPOSE) down
	docker compose -f $(DOCKER_COMPOSE) up -d

logs:
	@echo "📜 Logs Docker (tous services)..."
	docker compose -f $(DOCKER_COMPOSE) logs -f

logs-ollama:
	@echo "📜 Logs Ollama..."
	docker logs -f ollama

logs-vllm:
	@echo "📜 Logs vLLM..."
	docker logs -f vllm


# ============================================
# HEALTH
# ============================================

health:
	@echo "🔍 Vérification des services..."
	@curl -fsS http://localhost:11434/api/tags | jq '.models' \
		|| echo "❌ Ollama ne répond pas"
	@curl -fsS http://localhost:8000/v1/models | jq '.data' \
		|| echo "❌ vLLM ne répond pas"


# ============================================
# OLLAMA
# ============================================

ollama-pull:
	@echo "⬇️ Téléchargement des modèles Ollama..."
	ollama pull deepseek-r1:7b
	ollama pull qwen2.5:7b
	ollama pull llama3.1:8b

ollama-list:
	@echo "📦 Modèles Ollama installés :"
	ollama list


# ============================================
# QUALITY
# ============================================

quality: complexity maintainability size lint test
	@echo ""
	@echo "========================================"
	@echo " QUALITY CHECK PASSED"
	@echo "========================================"


complexity:
	@echo ""
	@echo "========================================"
	@echo " XENON - GLOBAL COMPLEXITY"
	@echo "========================================"
	$(XENON) \
		--max-absolute B \
		--max-modules B \
		--max-average A \
		--ignore "$(EXCLUDES)" \
		$(SRC)

	@echo ""
	@echo "========================================"
	@echo " RADON - COMPLEX BLOCKS"
	@echo "========================================"
	$(RADON) cc $(SRC) -s --min C


maintainability:
	@echo ""
	@echo "========================================"
	@echo " RADON - MAINTAINABILITY"
	@echo "========================================"
	$(RADON) mi $(SRC) -s


size:
	@echo ""
	@echo "========================================"
	@echo " RADON - RAW METRICS"
	@echo "========================================"
	$(RADON) raw $(SRC) -s


lint:
	@echo ""
	@echo "========================================"
	@echo " PYLINT"
	@echo "========================================"
	$(PYLINT) $(SRC)


# ============================================
# PYTEST PROJECT TESTS
# ============================================

test:
	@echo ""
	@echo "========================================"
	@echo " PYTEST (ENVIRONMENT=test)"
	@echo "========================================"

	@echo "🧹 Nettoyage du cache pytest..."
	rm -rf .pytest_cache

	@echo "🧹 Nettoyage des __pycache__..."
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +

	$(TEST_ENV) $(PYTEST) -vv -s


# ============================================
# FORGECODE AUTOMATED TESTS
# ============================================
# Toutes les cibles de test forcent ENVIRONMENT=test.
# Surcharge : ENVIRONMENT=debug make test-automated

test-automated:
	@echo "🧪 Running ForgeCode automated tests..."
	@echo "   ENVIRONMENT=$(or $(ENVIRONMENT),test) | OLLAMA_MAX_LOADED_MODELS=1 | TIMEOUT=$(AUTOMATED_TIMEOUT)s"
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER)

test-automated-verbose:
	@echo "🧪 Running ForgeCode automated tests (verbose)..."
	@echo "   ENVIRONMENT=debug | OLLAMA_MAX_LOADED_MODELS=1 | TIMEOUT=$(AUTOMATED_TIMEOUT)s"
	ENVIRONMENT=debug $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --verbose

test-report:
	@echo "📄 Showing ForgeCode test report..."
	@if [ -f test_report.json ]; then \
		$(PYTHON) -m json.tool test_report.json; \
	else \
		echo "❌ test_report.json not found."; \
		exit 1; \
	fi


# ============================================
# TEST CATEGORIES
# ============================================

test-filesystem:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test filesystem

test-ast:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test ast

test-patch:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test patch

test-project:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test project

test-shell:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test shell

test-web:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test web

test-git:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test git

test-autonomous:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test autonomous

test-system:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test system

test-slash:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test slash


# ============================================
# FULL AUTOMATED SUITE
# ============================================

test-full:
	@echo "🧪 Running full clean ForgeCode test suite (verbose)..."
	ENVIRONMENT=debug $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test all --verbose


# ============================================
# COMPILATION
# ============================================

compile:
	@echo "🐍 Vérification syntaxique Python..."
	$(PYTHON) -m py_compile \
		$(AUTOMATED_TEST) \
		tools/system/run_tests.py \
		tools/system/run_command.py


# ============================================
# CLEAN
# ============================================

clean:
	@echo "🧹 Nettoyage complet des fichiers temporaires et caches..."
	@echo "🗑️ Suppression des fichiers .pyc..."
	find . -name "*.pyc" -delete
	@echo "🗑️ Suppression des répertoires __pycache__..."
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	@echo "🗑️ Suppression du cache pytest..."
	rm -rf .pytest_cache/
	@echo "🗑️ Suppression du cache coverage..."
	rm -rf .coverage coverage.xml htmlcov/
	@echo "🗑️ Suppression du cache mypy..."
	rm -rf .mypy_cache/
	@echo "🗑️ Suppression des logs..."
	rm -f logs/*.log 2>/dev/null || true
	@echo "🗑️ Suppression des rapports de test..."
	rm -f test_report.json 2>/dev/null || true
	rm -f .forgecode_patch.json 2>/dev/null || true
	@echo "✅ Nettoyage terminé."
	@echo "ℹ️ Le workspace/ n'a pas été modifié."

clean-docker:
	@echo "🧹 Nettoyage Docker..."
	docker system prune -af --volumes

clean-workspace:
	@echo "🧹 Cleaning controlled test workspace..."
	$(PYTHON) -c "from pathlib import Path; import shutil; w=Path('workspace'); [p.unlink() for p in [w/'test.txt', w/'factorial.py', w/'test_factorial.py'] if p.exists() and p.is_file()]; shutil.rmtree(w/'src', ignore_errors=True)"
	@echo "✅ Test workspace cleaned."


reset: down clean clean-docker
	@echo "♻️ Reset complet terminé."
