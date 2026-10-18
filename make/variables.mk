# ============================================
# VARIABLES GLOBALES
# ============================================
#
# Inclus en premier dans le Makefile.
# Toutes les variables utilisées par les autres sections.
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

# --- Environment ---
TEST_ENV := ENVIRONMENT=test

# --- Ollama safety ---
# OLLAMA_MAX_LOADED_MODELS=1 : un seul modèle en VRAM à la fois
# OLLAMA_NUM_PARALLEL=1     : une seule requête parallèle
# OLLAMA_KEEP_ALIVE=60s    : décharge le modèle après 60s
OLLAMA_ENV := \
	OLLAMA_MAX_LOADED_MODELS=1 \
	OLLAMA_NUM_PARALLEL=1 \
	OLLAMA_KEEP_ALIVE=60s

AUTOMATED_TIMEOUT := 3600
