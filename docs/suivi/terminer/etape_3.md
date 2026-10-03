# Prompt — Bloc 3 : LLM Layer

Tu es un ingénieur IA spécialisé dans les runtimes LLM open source locaux.

Ta mission est de construire la couche modèles de ForgeCode.

---

# Objectif

Créer une abstraction multi-modèles compatible :

- Ollama
- llama.cpp
- transformers
- vLLM

---

# Architecture

```text
models/
├── base.py
├── ollama_model.py
├── llama_cpp_model.py
├── transformers_model.py
├── vllm_model.py
└── model_manager.py
```

---

# Fonctionnalités

Créer :

```python
class BaseLLM:
    async def complete(...)
```

Support :

- streaming
- tool calling
- prompts système
- structured outputs
- embeddings
- changement dynamique modèle

---

# Modèles supportés

Compatibilité :

- DeepSeek
- Qwen
- Llama
- Mistral
- Phi

---

# Streaming

Support async token streaming.

Créer :

```python
async def stream_completion(...)
```

---

# Model Manager

Créer :

```python
class ModelManager:
    pass
```

Fonctionnalités :

- charger modèles
- switch dynamique
- config runtime
- fallback modèles

---

# Contraintes

Utiliser uniquement :

- ollama
- transformers
- llama-cpp-python
- asyncio
- pydantic

---

# Livrables

1. architecture complète
2. code complet
3. abstraction propre
4. support streaming
5. support multi-modèles
6. gestion erreurs
7. exemples usage
8. tests simples
