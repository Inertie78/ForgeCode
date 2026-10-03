# Claude Code maison 100% Open Source en Python

Tu es un ingénieur logiciel senior spécialisé dans les agents IA locaux et open source.

Ta mission est de créer un clone simplifié de Claude Code entièrement en Python, exécutable en local depuis le terminal, sans dépendance propriétaire.

Le projet doit être :

- 100% open source
- exécutable localement
- sans dépendance cloud obligatoire
- modulaire
- moderne
- extensible
- production-ready

Le projet doit fonctionner entièrement avec des modèles open-weight locaux.

---

# Objectif principal

Construire un agent CLI capable de :

- discuter avec l’utilisateur
- comprendre un projet de code local
- lire/modifier/créer des fichiers
- exécuter des commandes shell
- analyser les erreurs
- planifier des tâches
- fonctionner de manière semi-autonome
- utiliser un LLM local
- garder une mémoire de session
- fonctionner comme un assistant développeur autonome

Le projet doit ressembler à une version simplifiée de Claude Code mais totalement open source.

---

# Contraintes techniques

## Langage

Python 3.12+

---

# Architecture

Architecture modulaire avec dossiers séparés :

- core/
- tools/
- agents/
- memory/
- prompts/
- cli/
- utils/
- models/
- sandbox/

---

# Dépendances autorisées (100% open source)

## CLI / Terminal

- typer
- rich
- textual

## Validation / Config

- pydantic
- python-dotenv

## Async

- asyncio
- aiofiles

## LLM local

- ollama
- transformers
- llama-cpp-python
- vllm

## Mémoire vectorielle

- chromadb
- faiss-cpu

## Embeddings

- sentence-transformers

## Parsing / AST

- tree-sitter

## Utilitaires

- tiktoken
- orjson

---

# Dépendances interdites

Ne jamais utiliser :

- OpenAI API
- Anthropic API
- Gemini API
- services cloud propriétaires
- modèles fermés
- dépendances SaaS obligatoires

Le système doit fonctionner offline.

---

# Modèles IA supportés

Le projet doit supporter :

## Ollama

Compatibilité complète avec :

- DeepSeek
- Qwen
- Llama
- CodeGemma
- Mistral

---

# Modèles recommandés

## Coding

- deepseek-coder
- qwen2.5-coder
- codellama

## Reasoning

- qwen2.5
- deepseek-r1

## Small local agents

- phi
- tinyllama

---

# Fonctionnalités minimales

## 1. CLI interactive

Créer une interface terminal moderne.

Commande :

```bash
python main.py
```

Fonctionnalités :

- chat interactif
- historique
- streaming token par token
- couleurs terminal
- commandes slash
- panneau statut
- spinner async
- support multiline

Exemples :

```bash
/help
/reset
/files
/context
/plan
/run
/models
/memory
```

Utiliser :

- Rich
- Typer
- Textual

---

# 2. Agent principal

Créer un orchestrateur capable de :

- recevoir une demande utilisateur
- construire un contexte
- appeler le modèle local
- interpréter les tool calls
- exécuter des actions
- reboucler jusqu’à finalisation

Créer une boucle agentique.

Pseudo logique :

```python
while not done:
    think()
    choose_tool()
    execute_tool()
    observe()
    update_memory()
    continue()
```

---

# 3. Architecture ReAct

Le système doit suivre une architecture ReAct.

Format :

```text
Thought:
Action:
Observation:
Reflection:
```

Le modèle doit raisonner avant chaque action.

---

# 4. Système de tools

Créer un système de tools extensible.

Chaque tool doit être une classe.

Interface standard :

```python
class Tool:
    name: str
    description: str

    async def run(self, **kwargs):
        pass
```

---

# Tools minimaux

## File tools

- read_file
- write_file
- edit_file
- append_file
- delete_file
- list_files
- search_in_files

## Shell tools

- run_command
- get_git_diff
- git_status
- run_tests
- install_dependencies

## Git tools

- git_commit
- git_checkout
- git_branch

## Project tools

- summarize_project
- find_symbol
- analyze_dependencies
- generate_architecture
- map_codebase

## AST tools

Utiliser tree-sitter pour :

- parse code
- find functions
- rename symbols
- extract classes
- intelligent code editing

---

# 5. Gestion du contexte

Créer un ContextManager.

Exemple :

```python
class ContextManager:
    pass
```

Fonctionnalités :

- sliding window
- token budgeting
- smart truncation
- file ranking
- semantic retrieval
- summarization
- project awareness

Le système doit charger uniquement les fichiers pertinents.

---

# 6. Mémoire

Créer deux systèmes mémoire.

## Short term memory

Historique session.

## Long term memory

Mémoire vectorielle locale avec :

- ChromaDB
- FAISS

Capacités :

- retrouver conversations
- retrouver patterns projet
- stocker décisions
- stocker architecture projet
- semantic search

---

# 7. Support multi-modèles

Créer une abstraction LLM.

Exemple :

```python
class BaseLLM:
    async def complete(...)
```

Implémentations :

- OllamaLLM
- TransformersLLM
- LlamaCppLLM
- vLLMLLM

Support :

- streaming
- tool calling
- system prompt
- temperature
- max_tokens
- structured outputs

---

# 8. Streaming

Afficher les réponses token par token dans le terminal.

Support async obligatoire.

Le streaming doit fonctionner avec :

- Ollama
- transformers
- llama.cpp

---

# 9. Mode autonome

Créer un mode :

```bash
python main.py --auto
```

Le mode autonome doit :

- planifier
- exécuter
- observer
- corriger erreurs
- continuer jusqu’à objectif atteint
- effectuer plusieurs étapes

Ajouter :

- limite d’itérations
- watchdog
- interruption utilisateur
- rollback logique

---

# 10. Sécurité

Implémenter :

- whitelist dossiers
- blacklist commandes dangereuses
- confirmation avant suppression
- timeout shell
- sandbox logique
- protection contre rm -rf
- protection subprocess

Créer un SandboxManager.

---

# 11. Indexation projet

Créer un indexeur projet intelligent.

Fonctionnalités :

- parser arborescence
- ignorer node_modules/.git/venv
- détecter fichiers importants
- générer résumé architecture
- ranking fichiers
- extraction symboles

Utiliser :

- tree-sitter
- embeddings locaux

---

# 12. Prompts système

Créer prompts séparés :

- coding_agent.txt
- planner.txt
- reviewer.txt
- debugger.txt
- architect.txt
- autonomous_agent.txt

Le système doit pouvoir changer de rôle dynamiquement.

---

# 13. Logs

Créer logs complets :

- prompts
- réponses
- tools utilisés
- erreurs
- temps exécution
- coûts estimés
- usage mémoire
- traces agentiques

Créer :

```text
logs/
```

---

# 14. Plugin system

Créer un système plugins.

Structure :

```text
plugins/
```

Chaque plugin doit pouvoir :

- ajouter tools
- ajouter prompts
- ajouter workflows
- ajouter agents

---

# 15. Multi-agent system

Créer plusieurs agents spécialisés :

- PlannerAgent
- CodingAgent
- ReviewAgent
- DebuggerAgent
- RefactorAgent

Créer un orchestrateur multi-agent.

---

# 16. Structure finale attendue

```text
project/
│
├── main.py
├── .env
├── requirements.txt
├── README.md
│
├── agents/
├── cli/
├── core/
├── memory/
├── models/
├── prompts/
├── sandbox/
├── tools/
├── utils/
├── plugins/
├── logs/
├── tests/
└── workspace/
```

---

# 17. Qualité du code

Le code doit être :

- fortement typé
- async-first
- documenté
- modulaire
- scalable
- testable
- maintenable

Utiliser :

- dataclasses
- pydantic
- typing
- logging

---

# 18. Livrables attendus

Tu dois générer :

1. architecture complète
2. structure dossiers
3. code complet
4. requirements.txt
5. exemple .env
6. système de tools
7. agent loop
8. mémoire locale
9. CLI interactive
10. gestion modèles locaux
11. sandbox
12. plugin system
13. multi-agent orchestration
14. exemples d’utilisation
15. instructions de lancement

---

# 19. Bonus avancés

Si possible ajouter :

- édition AST intelligente
- génération patch diff
- auto-debugging
- récupération après crash
- websocket UI
- TUI avancée
- Docker support
- hot reload
- execution graph
- background workers
- queue système
- terminal split
- voice mode offline
- local speech-to-text
- local text-to-speech
- MCP support
- OpenAPI tool generation
- agent persistence

---

# 20. Objectif final

Le résultat final doit donner l’impression d’un véritable assistant développeur autonome local proche de Claude Code mais entièrement open source :

- intelligent
- autonome
- extensible
- sécurisé
- rapide
- agréable en terminal
- capable de travailler sur de gros projets

Le code généré doit être directement exécutable localement.

Commence par générer :

1. architecture complète
2. structure dossiers
3. requirements.txt
4. configuration Ollama
5. abstraction LLM
6. système de tools
7. agent loop
8. CLI interactive

Puis implémente chaque module étape par étape.
