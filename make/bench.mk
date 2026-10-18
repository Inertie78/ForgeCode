# ============================================
# BENCHMARKS (agentic)
# ============================================
#
# Inclus depuis le Makefile principal.
# Toutes les cibles utilisent $(OLLAMA_ENV) pour éviter les OOM.
# ============================================

# ============================================
# VARIABLES
# ============================================

BENCH_TASKS_QUICK := \
	fibonacci \
	algo \
	bug_fix

BENCH_TASKS_REFACTOR := \
	refactor_split \
	refactor_complex_class \
	refactor_algorithmic \
	extract_class_with_decorators

BENCH_TASKS_QUALITY := \
	fix_subtle_bug \
	async_conversion

BENCH_TASKS_BASE := \
	api \
	feature \
	debug_complex \
	analysis_explore

BENCH_TASKS_ALL := \
	$(BENCH_TASKS_QUICK) \
	$(BENCH_TASKS_BASE) \
	$(BENCH_TASKS_REFACTOR) \
	$(BENCH_TASKS_QUALITY)

# Configs Ollama
BENCH_MODELS := 7b 14b 32b
BENCH_OLLAMA_CONFIGS := $(BENCH_MODELS) qwen3_27b qwen3_30b

# Configs GGUF (llama.cpp)
BENCH_GGUF_CONFIGS := \
	gguf_qwen7b \
	gguf_qwen7b_plain \
	gguf_deepseek7b \
	gguf_mistral7b \
	gguf_deepseek14b \
	gguf_llama31

# Toutes les configs (Ollama + GGUF)
BENCH_CONFIGS := $(BENCH_OLLAMA_CONFIGS) $(BENCH_GGUF_CONFIGS)

# ============================================
# PHONY
# ============================================

.PHONY: \
	bench-quick bench-7b bench-14b bench-32b \
	bench-qwen3-27b bench-qwen3-30b \
	bench-gguf-qwen7b bench-gguf-qwen7b-plain \
	bench-gguf-deepseek7b bench-gguf-mistral7b \
	bench-gguf-deepseek14b bench-gguf-llama31 \
	bench-quick-tasks \
	bench-refactor bench-refactor-7b bench-refactor-14b \
	bench-quality bench-quality-7b bench-quality-14b \
	bench-task bench-all bench-all-configs bench-all-ollama bench-all-gguf \
	bench-multi bench-multi-14b bench-multi-32b \
	bench-verify bench-summary bench-report \
	bench-clean bench-clean-reports bench-list

# ============================================
# MONO-MODÈLE OLLAMA (13 tâches, ~25-40 min)
# ============================================

bench-quick: bench-7b

bench-7b:
	@echo "🚀 Bench 7b sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-14b:
	@echo "🚀 Bench 14b sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_14b.json 2>&1 | tail -2; \
	done'

bench-32b:
	@echo "🚀 Bench 32b sur $(words $(BENCH_TASKS_ALL)) tâches (peut être lent + timeout Ollama)..."
	@echo "ℹ️  Préchargement du 32b (attente 120s)..."
	@bash -c '$(OLLAMA_ENV) ollama run qwen2.5-coder:32b-instruct-q4_K_M "test" > /dev/null 2>&1 & \
		PID=$$!; \
		sleep 120; \
		if kill -0 $$PID 2>/dev/null; then \
			echo "⚠️  32b toujours en chargement après 120s (le bench peut timeout)"; \
		fi; \
		kill $$PID 2>/dev/null || true'
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_32b.json 2>&1 | tail -2; \
	done'

bench-qwen3-27b:
	@echo "🚀 Bench qwen3.6:27b sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_qwen3_27b.json 2>&1 | tail -2; \
	done'

bench-qwen3-30b:
	@echo "🚀 Bench qwen3-coder:30b sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_qwen3_30b.json 2>&1 | tail -2; \
	done'

# ============================================
# MONO-MODÈLE GGUF (llama.cpp)
# ============================================

bench-gguf-qwen7b:
	@echo "🚀 Bench gguf_qwen7b (llama.cpp) sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_gguf_qwen7b.json 2>&1 | tail -2; \
	done'

bench-gguf-qwen7b-plain:
	@echo "🚀 Bench gguf_qwen7b_plain (llama.cpp, non-coder) sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_gguf_qwen7b_plain.json 2>&1 | tail -2; \
	done'

bench-gguf-deepseek7b:
	@echo "🚀 Bench gguf_deepseek7b (llama.cpp) sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_gguf_deepseek7b.json 2>&1 | tail -2; \
	done'

bench-gguf-mistral7b:
	@echo "🚀 Bench gguf_mistral7b (llama.cpp) sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_gguf_mistral7b.json 2>&1 | tail -2; \
	done'

bench-gguf-deepseek14b:
	@echo "🚀 Bench gguf_deepseek14b (llama.cpp) sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_gguf_deepseek14b.json 2>&1 | tail -2; \
	done'

bench-gguf-llama31:
	@echo "🚀 Bench gguf_llama31 (llama.cpp) sur $(words $(BENCH_TASKS_ALL)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_ALL); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_gguf_llama31.json 2>&1 | tail -2; \
	done'

# ============================================
# PAR CATÉGORIE (7b par défaut)
# ============================================

bench-quick-tasks:
	@echo "🚀 Bench quick (7b) sur $(words $(BENCH_TASKS_QUICK)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_QUICK); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-refactor: bench-refactor-7b

bench-refactor-7b:
	@echo "🚀 Bench refactor (7b) sur $(words $(BENCH_TASKS_REFACTOR)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_REFACTOR); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-refactor-14b:
	@echo "🚀 Bench refactor (14b) sur $(words $(BENCH_TASKS_REFACTOR)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_REFACTOR); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_14b.json 2>&1 | tail -2; \
	done'

bench-quality: bench-quality-7b

bench-quality-7b:
	@echo "🚀 Bench quality (7b) sur $(words $(BENCH_TASKS_QUALITY)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_QUALITY); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_7b.json 2>&1 | tail -2; \
	done'

bench-quality-14b:
	@echo "🚀 Bench quality (14b) sur $(words $(BENCH_TASKS_QUALITY)) tâches..."
	@bash -c 'for task in $(BENCH_TASKS_QUALITY); do \
		echo "  --- $$task ---"; \
		rm -rf workspace/* 2>/dev/null; \
		$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
			--models-config config/models_14b.json 2>&1 | tail -2; \
	done'

# ============================================
# MONO-TÂCHE
# Usage : make bench-task TASK=refactor_split MODEL=7b
# ============================================

bench-task:
	@if [ -z "$(TASK)" ] || [ -z "$(MODEL)" ]; then \
		echo "❌ Usage: make bench-task TASK=<task_id> MODEL=<7b|14b|32b|qwen3_27b|qwen3_30b|gguf_qwen7b|gguf_qwen7b_plain|gguf_deepseek7b|gguf_mistral7b|gguf_deepseek14b|gguf_llama31>"; \
		echo "   Exemples :"; \
		echo "     make bench-task TASK=refactor_split MODEL=7b"; \
		echo "     make bench-task TASK=fibonacci MODEL=gguf_qwen7b"; \
		exit 1; \
	fi; \
	echo "🚀 Bench $(MODEL) sur task=$(TASK)..."; \
	rm -rf workspace/* 2>/dev/null; \
	$(OLLAMA_ENV) forge benchmark --mode orch --task $(TASK) --runs 1 \
		--models-config config/models_$(MODEL).json 2>&1 | tail -5

# ============================================
# COMPLET
# ============================================

bench-all:
	@echo "🚀 Bench COMPLET (Ollama 3 modèles) : $(words $(BENCH_TASKS_ALL)) tâches..."
	@echo "⚠️  Durée estimée : 2h (7b) + 4h (14b) + 10h (32b) = ~16h"
	@for model in $(BENCH_MODELS); do \
		echo "════════════════════════════════════════"; \
		echo "  MODÈLE : $$model"; \
		echo "════════════════════════════════════════"; \
		for task in $(BENCH_TASKS_ALL); do \
			echo "  --- Task: $$task ---"; \
			rm -rf workspace/* 2>/dev/null; \
			$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
				--models-config config/models_$$model.json 2>&1 | tail -2; \
		done; \
	done

bench-all-ollama:
	@echo "🚀 Bench COMPLET (Ollama $(words $(BENCH_OLLAMA_CONFIGS)) configs) : $(words $(BENCH_TASKS_ALL)) tâches"
	@echo "⚠️  Durée estimée : ~20 min"
	@echo ""
	@for cfg in $(BENCH_OLLAMA_CONFIGS); do \
		echo "════════════════════════════════════════"; \
		echo "  CONFIG : models_$$cfg.json"; \
		echo "════════════════════════════════════════"; \
		for task in $(BENCH_TASKS_ALL); do \
			echo "  --- Task: $$task ---"; \
			rm -rf workspace/* 2>/dev/null; \
			$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
				--models-config config/models_$$cfg.json 2>&1 | tail -2; \
		done; \
	done
	@echo "✅ Bench OLLAMA terminé."

bench-all-gguf:
	@echo "🚀 Bench COMPLET (GGUF $(words $(BENCH_GGUF_CONFIGS)) configs) : $(words $(BENCH_TASKS_ALL)) tâches"
	@echo "⚠️  Durée estimée : ~1h30 (llama.cpp recharge le modèle à chaque run)"
	@echo ""
	@for cfg in $(BENCH_GGUF_CONFIGS); do \
		echo "════════════════════════════════════════"; \
		echo "  CONFIG : models_$$cfg.json"; \
		echo "════════════════════════════════════════"; \
		for task in $(BENCH_TASKS_ALL); do \
			echo "  --- Task: $$task ---"; \
			rm -rf workspace/* 2>/dev/null; \
			$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
				--models-config config/models_$$cfg.json 2>&1 | tail -2; \
		done; \
	done
	@echo "✅ Bench GGUF terminé."

bench-all-configs:
	@echo "🚀 Bench COMPLET : $(words $(BENCH_CONFIGS)) configs × $(words $(BENCH_TASKS_ALL)) tâches"
	@echo "⚠️  Durée estimée : ~22h (5 Ollama + 6 GGUF)"
	@echo ""
	@for cfg in $(BENCH_CONFIGS); do \
		echo "════════════════════════════════════════"; \
		echo "  CONFIG : models_$$cfg.json"; \
		echo "════════════════════════════════════════"; \
		for task in $(BENCH_TASKS_ALL); do \
			echo "  --- Task: $$task ---"; \
			rm -rf workspace/* 2>/dev/null; \
			$(OLLAMA_ENV) forge benchmark --mode orch --task $$task --runs 1 \
				--models-config config/models_$$cfg.json 2>&1 | tail -2; \
		done; \
	done
	@echo "✅ Bench COMPLET terminé."

# ============================================
# MULTI-MODÈLES CIBLÉ
# ============================================

bench-multi: bench-7b bench-14b bench-32b
	@echo "✅ Bench multi-modèles terminé (7b + 14b + 32b)."

bench-multi-14b: bench-7b bench-14b
	@echo "✅ Bench multi-modèles terminé (7b + 14b)."

bench-multi-32b: bench-7b bench-32b
	@echo "✅ Bench multi-modèles terminé (7b + 32b)."

# ============================================
# DIAGNOSTIC ET RAPPORTS
# ============================================

bench-verify:
	@$(PYTHON) scripts/bench_verify.py

bench-summary:
	@echo "📊 Résumé court des derniers runs..."
	@python3 scripts/bench_compare.py --last 13

bench-report:
	@echo "📊 Comparaison complète..."
	@python3 scripts/bench_compare.py

bench-clean:
	@echo "🧹 Nettoyage des runs de benchmark..."
	@rm -f src/forgecode/benchmarks/agentic/runs/*.json
	@rm -f src/forgecode/benchmarks/agentic/runs/current.json
	@rm -f src/forgecode/benchmarks/agentic/report.md
	@echo "✅ Runs nettoyés."

bench-clean-reports:
	@echo "🧹 Nettoyage des rapports markdown (préserve les JSON)..."
	@rm -f src/forgecode/benchmarks/agentic/report.md
	@echo "✅ Rapports nettoyés."

bench-list:
	@forge benchmark --list-tasks
