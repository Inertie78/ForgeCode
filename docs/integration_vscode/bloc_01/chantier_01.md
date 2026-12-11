CHANTIER 01 — Audit de l'existant
1. Objectif

Identifier précisément les composants de ForgeCode qui peuvent être réutilisés pour construire une intégration VS Code.

L'objectif est d'éviter de créer un second moteur agentique ou de dupliquer les fonctionnalités déjà présentes.

2. Périmètre technique
2.1 Gestion des modèles

Répertoire :

src/forgecode/models/

Fichiers importants :

core/model_manager.py
core/model_factory.py
core/model_loader.py
core/model_registry.py
core/lazy_llm.py
core/bootstrap.py
core/base.py
core/config_loader.py

Backends :

backends/ollama/
backends/llama_cpp/

Objectif de l'audit :

Comprendre l'initialisation des modèles.
Identifier comment obtenir une instance LLM.
Identifier les mécanismes de sélection.
Vérifier si plusieurs sessions peuvent partager un modèle.
Identifier les contraintes de concurrence.
2.2 Gestion du chat

Répertoire :

src/forgecode/chat/

Fichiers importants :

runtime/chat_loop.py
runtime/router.py
runtime/streaming.py
core/chat_modes.py
ui/state.py
ui/renderer.py

Objectif de l'audit :

Identifier le point d'entrée du chat.
Comprendre le cycle de traitement d'un message.
Identifier les mécanismes de streaming.
Déterminer ce qui dépend directement de Rich et du terminal.
Identifier les composants indépendants de l'interface utilisateur.
2.3 Orchestrateur

Répertoire :

src/forgecode/agents/orchestrator/

Fichiers importants :

base.py
agent_factory.py
components.py
execution_context.py
state.py
planner_flow/
patch_pipeline/
tool_registry/
executor/

Objectif de l'audit :

Identifier les méthodes publiques de l'orchestrateur.
Comprendre la gestion de son état.
Identifier les événements disponibles.
Déterminer comment exposer les actions des agents.
Vérifier les possibilités d'interruption.
2.4 Boucle autonome

Fichier :

src/forgecode/core/agent/autonomous_loop.py

Composants associés :

core/planning/
memory/procedural.py
memory/plan_record.py

Objectif :

Identifier le point d'entrée de la boucle autonome.
Comprendre son fonctionnement asynchrone.
Identifier les possibilités de suivi des itérations.
Déterminer comment récupérer le résultat final.
2.5 Contexte et indexation

Répertoire :

src/forgecode/core/context/

Composants :

context_builder.py
context_manager.py
file_reader.py
file_scanner.py
file_scorer.py
tokenizer.py

Répertoire complémentaire :

src/forgecode/core/indexer/

Objectif :

Comprendre comment le workspace est analysé.
Identifier les mécanismes de sélection des fichiers.
Déterminer comment transmettre un workspace depuis VS Code.
2.6 Sécurité

Répertoire :

src/forgecode/sandbox/

Composants :

gateway.py
manager.py
permissions.py
confirmations.py
process_limits.py
security_logs.py

Objectif :

Identifier les contrôles de sécurité.
Comprendre les confirmations utilisateur.
Garantir que l'API ne contourne aucune permission.
Définir les limites d'accès aux fichiers.
3. Dépendances existantes

Le projet possède déjà :

aiohttp
httpx
aiofiles
pydantic
pydantic-settings

Aucune dépendance FastAPI, Uvicorn ou Starlette n'apparaît dans les dépendances déclarées du pyproject.toml fourni.

Le choix du framework serveur sera effectué dans le chantier 02.

4. Travail demandé

Pour chaque composant :

Lire le code source.
Identifier les classes et fonctions publiques.
Identifier les dépendances.
Identifier les contraintes de cycle de vie.
Identifier les possibilités de réutilisation.
Documenter les risques d'intégration.
Ajouter les références de fichiers et méthodes pertinentes.
5. Livrables

Créer un rapport d'audit contenant :

Les points d'entrée réutilisables.
Les dépendances entre composants.
Les interfaces publiques.
Les contraintes asynchrones.
Les adaptations nécessaires.
Les composants à ne pas exposer directement.
6. Critères de validation
Tous les composants principaux ont été examinés.
Les points d'entrée sont identifiés précisément.
Les dépendances critiques sont documentées.
Les contraintes de sécurité sont identifiées.
Aucune duplication inutile du moteur n'est prévue.
7. État

Statut : À faire

Dépendances : Aucune

Livrable attendu : Rapport d'audit technique de ForgeCode.
