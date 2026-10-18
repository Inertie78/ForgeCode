# ============================================
# CONTEXT RANKING (bench du ranking de contexte)
# ============================================
#
# Inclus depuis le Makefile principal via :
#     include make/context-rank.mk
#
# Prérequis :
#   - make context-rank-download-all   (une seule fois, online)
#   - sentence-transformers installé   (pip install -e '.[semantic]')
#
# Le bench est offline par défaut : HF_HUB_OFFLINE=1.
# Le modèle SBERT doit être en cache (voir context-rank-download-*).
# ============================================

# ============================================
# VARIABLES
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

# Cache local des modèles SBERT (utilisé par les cibles download-*)
SBERT_CACHE ?= $(HOME)/models/sbert

# ============================================
# PHONY
# ============================================

.PHONY: \
	context-rank context-rank-all \
	context-rank-lexical context-rank-bm25 \
	context-rank-sbert context-rank-hybrid \
	context-rank-md context-rank-json context-rank-reports \
	context-rank-top-k \
	context-rank-sbert-mpnet context-rank-sbert-minilm \
	context-rank-download-sbert context-rank-download-mpnet \
	context-rank-download-all \
	context-rank-clean context-rank-list

# ============================================
# RACCOURCI GÉNÉRIQUE
# ============================================

# `make context-rank` = toutes les stratégies sur stdout (Markdown)
context-rank: context-rank-all

# ============================================
# PAR STRATÉGIE (rapide, une seule)
# ============================================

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

# ============================================
# TOUTES LES STRATÉGIES (défaut)
# ============================================

context-rank-all:
	@echo "🧪 [context-rank] toutes les stratégies ($(CONTEXT_RANK_STRATEGIES))"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -m forgecode.benchmarks.context_ranking.run \
		--dataset $(CONTEXT_RANK_DATASET) \
		--strategies $(CONTEXT_RANK_STRATEGIES)

# ============================================
# SORTIE MARKDOWN / JSON DANS UN FICHIER
# ============================================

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

# ============================================
# TOP_K CONFIGURABLE
# Usage : make context-rank-top-k TOP_K=20
# ============================================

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

# ============================================
# BENCHMARK DES MODÈLES SBERT (D-RANK-4)
# ============================================
# Compare all-mpnet-base-v2 à all-MiniLM-L6-v2.
# Utilisé pour décider quel modèle SBERT mettre en défaut.

context-rank-sbert-mpnet:
	@echo "🧪 [context-rank] SBERT = all-mpnet-base-v2"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -c "from forgecode.benchmarks.context_ranking.loader import load_dataset; \
from forgecode.benchmarks.context_ranking.ranker import benchmark_ranking; \
from forgecode.core.context.ranking.config import RankingConfig, SBERTConfig; \
ds = load_dataset('$(CONTEXT_RANK_DATASET)'); \
cfg = RankingConfig(sbert=SBERTConfig(model='all-mpnet-base-v2')); \
results = benchmark_ranking(ds, strategies=['sbert'], config=cfg); \
print('SBERT (mpnet):', results['sbert'].as_dict())"

context-rank-sbert-minilm:
	@echo "🧪 [context-rank] SBERT = all-MiniLM-L6-v2"
	@$(CONTEXT_RANK_ENV) $(PYTHON) -c "from forgecode.benchmarks.context_ranking.loader import load_dataset; \
from forgecode.benchmarks.context_ranking.ranker import benchmark_ranking; \
from forgecode.core.context.ranking.config import RankingConfig, SBERTConfig; \
ds = load_dataset('$(CONTEXT_RANK_DATASET)'); \
cfg = RankingConfig(sbert=SBERTConfig(model='all-MiniLM-L6-v2')); \
results = benchmark_ranking(ds, strategies=['sbert'], config=cfg); \
print('SBERT (MiniLM):', results['sbert'].as_dict())"

# ============================================
# TÉLÉCHARGEMENT INITIAL DES MODÈLES SBERT
# ============================================
# Une seule fois, online autorisé (pas de CONTEXT_RANK_ENV).
# À lancer AVANT le premier `make context-rank-sbert`.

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

# ============================================
# NETTOYAGE DES RAPPORTS
# ============================================

context-rank-clean:
	@echo "🧹 [context-rank] nettoyage des rapports"
	@rm -rf $(CONTEXT_RANK_REPORT_DIR)
	@echo "✅ $(CONTEXT_RANK_REPORT_DIR)/ supprimé"

# ============================================
# LISTE DES DATASETS DISPONIBLES
# ============================================

context-rank-list:
	@echo "📚 Datasets disponibles :"
	@find src/forgecode/benchmarks/context_ranking/datasets -name "*.json" \
		-exec basename {} \;
