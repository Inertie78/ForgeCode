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
	clean clean-docker clean-workspace reset compile config \
	bench-quick bench-7b bench-14b bench-32b \
	bench-refactor bench-refactor-7b bench-refactor-14b \
	bench-quality bench-quality-7b bench-quality-14b \
	bench-task bench-all bench-multi bench-multi-14b bench-multi-32b \
	bench-verify bench-summary bench-report bench-clean bench-clean-reports bench-list \
	context-rank context-rank-all \
	context-rank-lexical context-rank-bm25 context-rank-sbert context-rank-hybrid \
	context-rank-md context-rank-json context-rank-reports \
	context-rank-top-k context-rank-sbert-mpnet \
	context-rank-clean context-rank-list \
	context-rank-download-sbert context-rank-download-mpnet context-rank-download-all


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
# BENCHMARKS
# ============================================

# --- Tâches par catégorie ---

# Catégorie "quick" : 3 tâches très rapides (~5 min)
BENCH_TASKS_QUICK := \
	fibonacci \
	algo \
	bug_fix

# Catégorie "refactor" : 4 tâches de refactoring (~30 min)
BENCH_TASKS_REFACTOR := \
	refactor_split \
	refactor_complex_class \
	refactor_algorithmic \
	extract_class_with_decorators

# Catégorie "quality" : 2 tâches de qualité (~15 min)
BENCH_TASKS_QUALITY := \
	fix_subtle_bug \
	async_conversion

# Catégorie "base" : 4 tâches simples (~15 min)
BENCH_TASKS_BASE := \
	api \
	feature \
	debug_complex \
	analysis_explore

# Toutes les tâches valides (13)
BENCH_TASKS_ALL := \
	$(BENCH_TASKS_QUICK) \
	$(BENCH_TASKS_BASE) \
	$(BENCH_TASKS_REFACTOR) \
	$(BENCH_TASKS_QUALITY)

BENCH_MODELS := 7b 14b 32b


# --- Bench mono-modèle (13 tâches, ~25-40 min) ---

bench-quick: bench-7b

bench-7b:
	@echo "🚀 Bench 7b sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-14b:
	@echo "🚀 Bench 14b sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_14b.json 2>&1 | tail -2; \
	done'

bench-32b:
	@echo "🚀 Bench 32b sur $(words $(BENCH_TASKS_ALL)) tâches (peut être lent + timeout Ollama)..."
	@echo "ℹ️  Préchargement du 32b..."
	@bash -c 'ollama run qwen2.5-coder:32b-instruct-q4_K_M "test" > /dev/null 2>&1 & \
		PID=$$!; \
		sleep 45; \
		kill $$PID 2>/dev/null || true'
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_32b.json 2>&1 | tail -2; \
	done'


# --- Bench par catégorie de tâches (7b par défaut) ---

bench-quick-tasks:
	@echo "🚀 Bench quick (7b) sur $(words $(BENCH_TASKS_QUICK)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_QUICK); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-refactor: bench-refactor-7b

bench-refactor-7b:
	@echo "🚀 Bench refactor (7b) sur $(words $(BENCH_TASKS_REFACTOR)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_REFACTOR); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-refactor-14b:
	@echo "🚀 Bench refactor (14b) sur $(words $(BENCH_TASKS_REFACTOR)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_REFACTOR); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_14b.json 2>&1 | tail -2; \
	done'

bench-quality: bench-quality-7b

bench-quality-7b:
	@echo "🚀 Bench quality (7b) sur $(words $(BENCH_TASKS_QUALITY)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_QUALITY); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-quality-14b:
	@echo "🚀 Bench quality (14b) sur $(words $(BENCH_TASKS_QUALITY)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_QUALITY); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_14b.json 2>&1 | tail -2; \
	done'


# --- Bench mono-tâche ---
# Usage : make bench-task TASK=refactor_split MODEL=7b
bench-task:
	@if [ -z "$(TASK)" ] || [ -z "$(MODEL)" ]; then \
		echo "❌ Usage: make bench-task TASK=<task_id> MODEL=<7b|14b|32b>"; \
		echo "   Exemples :"; \
		echo "     make bench-task TASK=refactor_split MODEL=7b"; \
		echo "     make bench-task TASK=fix_subtle_bug MODEL=14b"; \
		exit 1; \
	fi; \
	echo "🚀 Bench $(MODEL) sur task=$(TASK)..."; \
	rm -rf workspace/* 2>/dev/null; \
	forge benchmark --mode orch --task $(TASK) --runs 1 \
		--models-config config/models_$(MODEL).json 2>&1 | tail -5


# --- Bench complet (3 modèles × 13 tâches, ~16h) ---

bench-all:
	@echo "🚀 Bench COMPLET : 3 modèles × $(words $(BENCH_TASKS_ALL)) tâches..."
	@echo "⚠️  Durée estimée : 2h (7b) + 4h (14b) + 10h (32b) = ~16h"
	@echo ""
	@for model in $(BENCH_MODELS); do \
		echo "════════════════════════════════════════"; \
		echo "  MODÈLE : $$model"; \
		echo "════════════════════════════════════════"; \
		for task in $(BENCH_TASKS_ALL); do \
			echo "  --- Task: $$task ---"; \
			rm -rf workspace/* 2>/dev/null; \
			forge benchmark --mode orch --task $$task --runs 1 \
				--models-config config/models_$$model.json 2>&1 | tail -2; \
		done; \
	done


# --- Bench multi-modèles ciblé ---

bench-multi: bench-7b bench-14b bench-32b
	@echo "✅ Bench multi-modèles terminé (7b + 14b + 32b sur $(words $(BENCH_TASKS_ALL)) tâches)."

bench-multi-14b: bench-7b bench-14b
	@echo "✅ Bench multi-modèles terminé (7b + 14b sur $(words $(BENCH_TASKS_ALL)) tâches)."

bench-multi-32b: bench-7b bench-32b
	@echo "✅ Bench multi-modèles terminé (7b + 32b sur $(words $(BENCH_TASKS_ALL)) tâches)."


# --- Diagnostic et rapports ---

bench-verify:
	@echo "🔍 Vérification des tâches de bench..."
	@python3 -c 'import json; from pathlib import Path; \
tasks_dir = Path("src/forgecode/benchmarks/agentic/tasks"); \
[print(f"  {'\''❌'\'' if not (tasks_dir / d.get('\''expected'\'', {}).get('\''external_tests'\'', '\'''\'')) .exists() else '\''✅'\''} {f.stem:<35} : {d.get('\''expected'\'', {}).get('\''external_tests'\'', '\''(pas de tests externes)'\'')}") for f in sorted(tasks_dir.glob("*.json")) for d in [json.loads(f.read_text())] if True]'

bench-summary:
	@echo "📊 Résumé court des derniers runs..."
	@python3 scripts/bench_compare.py --last 13

bench-report:
	@echo "📊 Comparaison complète..."
	@python3 scripts/bench_compare.py

bench-clean:
	@echo "🧹 Nettoyage des runs de benchmark..."
	@rm -f src/forgecode/benchmarks/agentic/runs/*.json
	@rm -f src/forgecode/benchmarks/agentic/report.md
	@echo "✅ Runs nettoyés."

bench-clean-reports:
	@echo "🧹 Nettoyage des rapports markdown (préserve les JSON)..."
	@rm -f src/forgecode/benchmarks/agentic/report.md
	@echo "✅ Rapports nettoyés."

bench-list:
	@forge benchmark --list-tasks


# ============================================
# CONTEXT RANKING (bench du ranking de contexte)
# ============================================

CONTEXT_RANK_DATASET := src/forgecode/benchmarks/context_ranking/datasets/forgecode_queries.json
CONTEXT_RANK_STRATEGIES := lexical,bm25,sbert,hybrid
CONTEXT_RANK_REPORT_DIR := reports/context_ranking

# Offline par défaut : aucun appel HuggingFace pendant le bench.
# Le modèle SBERT doit déjà être en cache (voir `context-rank-download-sbert`).
CONTEXT_RANK_ENV := \
	HF_HUB_OFFLINE=1 \
	TRANSFORMERS_OFFLINE=1 \
	HF_HUB_DISABLE_TELEMETRY=1 \
	HF_HUB_DISABLE_PROGRESS_BARS=1

SBERT_CACHE ?= $(HOME)/models/sbert

# --- Raccourci générique ---

context-rank: context-rank-all

# --- Par stratégie (rapide, une seule) ---

context-rank-lexical:
	@echo "🧪 [context-rank] strategy=lexical"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies lexical

context-rank-bm25:
	@echo "🧪 [context-rank] strategy=bm25"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies bm25

context-rank-sbert:
	@echo "🧪 [context-rank] strategy=sbert"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies sbert

context-rank-hybrid:
	@echo "🧪 [context-rank] strategy=hybrid"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies hybrid

# --- Toutes les stratégies (défaut) ---

context-rank-all:
	@echo "🧪 [context-rank] toutes les stratégies ($(CONTEXT_RANK_STRATEGIES))"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies $(CONTEXT_RANK_STRATEGIES)

# --- Sortie Markdown / JSON dans un fichier ---

context-rank-md:
	@echo "📄 [context-rank] rapport Markdown → $(CONTEXT_RANK_REPORT_DIR)/report.md"
	@mkdir -p $(CONTEXT_RANK_REPORT_DIR)
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies $(CONTEXT_RANK_STRATEGIES) \
		--output $(CONTEXT_RANK_REPORT_DIR)/report.md

context-rank-json:
	@echo "📄 [context-rank] rapport JSON → $(CONTEXT_RANK_REPORT_DIR)/report.json"
	@mkdir -p $(CONTEXT_RANK_REPORT_DIR)
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies $(CONTEXT_RANK_STRATEGIES) \
		--output $(CONTEXT_RANK_REPORT_DIR)/report.json

# --- Les deux formats d'un coup ---

context-rank-reports: context-rank-md context-rank-json
	@echo "✅ Rapports Markdown + JSON générés dans $(CONTEXT_RANK_REPORT_DIR)/"

# --- Bench avec top_k configurable (usage : make context-rank-top-k TOP_K=20) ---

context-rank-top-k:
	@if [ -z "$(TOP_K)" ]; then \
		echo "❌ Usage: make context-rank-top-k TOP_K=<int>=10"; \
		exit 1; \
	fi; \
	echo "🧪 [context-rank] top_k=$(TOP_K)"; \
	$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies $(CONTEXT_RANK_STRATEGIES) \
		--top-k $(TOP_K)

# --- Benchmark du modèle SBERT (D-RANK-4) ---
# Compare all-mpnet-base-v2 à all-MiniLM-L6-v2 (défaut)

context-rank-sbert-mpnet:
	@echo "🧪 [context-rank] SBERT = all-mpnet-base-v2"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -c "from forgecode.benchmarks.context_ranking.loader import load_dataset; \
from forgecode.benchmarks.context_ranking.ranker import benchmark_ranking; \
from forgecode.core.context.ranking.config import RankingConfig, SBERTConfig; \
ds = load_dataset('$(CONTEXT_RANK_DATASET)'); \
cfg = RankingConfig(sbert=SBERTConfig(model='all-mpnet-base-v2')); \
results = benchmark_ranking(ds, strategies=['sbert'], config=cfg); \
print('SBERT (mpnet):', results['sbert'].as_dict())"

# --- Téléchargement initial des modèles SBERT (une seule fois, online) ---
# À lancer AVANT le premier `make context-rank-sbert`.
# Sans $(CONTEXT_RANK_ENV) : le réseau est autorisé ici.

context-rank-download-sbert:
	@echo "⬇️  Téléchargement all-MiniLM-L6-v2 dans $(SBERT_CACHE)..."
	@mkdir -p $(SBERT_CACHE)
	@$(PYTHON) -c "from sentence_transformers import SentenceTransformer; \
SentenceTransformer('all-MiniLM-L6-v2', cache_folder='$(SBERT_CACHE)')"
	@echo "✅ all-MiniLM-L6-v2 téléchargé."

context-rank-download-mpnet:
	@echo "⬇️  Téléchargement all-mpnet-base-v2 dans $(SBERT_CACHE)..."
	@mkdir -p $(SBERT_CACHE)
	@$(PYTHON) -c "from sentence_transformers import SentenceTransformer; \
SentenceTransformer('all-mpnet-base-v2', cache_folder='$(SBERT_CACHE)')"
	@echo "✅ all-mpnet-base-v2 téléchargé."

context-rank-download-all: context-rank-download-sbert context-rank-download-mpnet
	@echo "✅ Tous les modèles SBERT sont en cache dans $(SBERT_CACHE)."

# --- Nettoyage des rapports ---

context-rank-clean:
	@echo "🧹 [context-rank] nettoyage des rapports"
	@rm -rf $(CONTEXT_RANK_REPORT_DIR)
	@echo "✅ $(CONTEXT_RANK_REPORT_DIR)/ supprimé"

# --- Liste les datasets disponibles ---

context-rank-list:
	@echo "📚 Datasets disponibles :"
	@find src/forgecode/benchmarks/context_ranking/datasets -name "*.json" \
		-exec basename {} \;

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
