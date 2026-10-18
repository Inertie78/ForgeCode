# ============================================
# ForgeCode - Makefile (orchestrateur)
# ============================================
#
# Ce Makefile ne contient QUE les includes et les cibles
# principales. Toutes les sections sont dans make/*.mk :
#
#   make/variables.mk    — variables globales (SRC, PYTHON, OLLAMA_ENV...)
#   make/docker.mk       — Docker, health, ollama-pull/list
#   make/quality.mk      — pylint, xenon, radon
#   make/tests.mk        — pytest, test-automated, test-*
#   make/bench.mk        — benchmark agentique (7b/14b/32b/qwen3)
#   make/context-rank.mk — benchmark ranking de contexte
#   make/clean.mk        — clean, reset
# ============================================

# ============================================
# INCLUDES
# ============================================
include make/variables.mk
include make/docker.mk
include make/quality.mk
include make/tests.mk
include make/bench.mk
include make/context-rank.mk
include make/clean.mk

# ============================================
# PHONY (cibles principales)
# ============================================
.PHONY: run cli config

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
