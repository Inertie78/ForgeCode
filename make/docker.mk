# ============================================
# DOCKER + HEALTH + OLLAMA
# ============================================

.PHONY: up down restart logs logs-ollama logs-vllm health ollama-pull ollama-list

# --- Docker services ---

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

# --- Health ---

health:
	@echo "🔍 Vérification des services..."
	@curl -fsS http://localhost:11434/api/tags | jq '.models' \
		|| echo "❌ Ollama ne répond pas"
	@curl -fsS http://localhost:8000/v1/models | jq '.data' \
		|| echo "❌ vLLM ne répond pas"

# --- Ollama ---

ollama-pull:
	@echo "⬇️ Téléchargement des modèles Ollama..."
	ollama pull deepseek-r1:7b
	ollama pull qwen2.5:7b
	ollama pull llama3.1:8b

ollama-list:
	@echo "📦 Modèles Ollama installés :"
	ollama list
