JOURNAL — BLOC 01
Étude et architecture

Ce journal conserve l'historique chronologique des travaux du bloc 01.

Chaque chantier doit y faire l'objet d'une entrée avec ses modifications, ses décisions et ses résultats.

2026-12-06 — Initialisation du bloc
Actions
Création de la structure documentaire de l'intégration VS Code.
Définition des objectifs du bloc 01.
Identification des trois premiers chantiers.
Définition des contraintes générales du projet.
État de l'audit

Les éléments suivants ont été identifiés dans l'architecture existante :

Backends Ollama et llama.cpp.
ModelManager et ModelRouter.
AgentOrchestrator.
AutonomousLoop.
Chat interactif.
Runtime de streaming existant.
Context Engine.
Mémoire procédurale.
Sandbox et gestion des permissions.
Outils de manipulation des fichiers et des patches.
Points à approfondir
Cycle de vie du moteur et des modèles.
Initialisation de l'orchestrateur.

Possibilité de réutiliser directement le runtime de chat.
Gestion des sessions indépendantes.
Compatibilité entre asyncio et le serveur API.
Gestion des événements agentiques.
Gestion des confirmations utilisateur.
Décisions

Aucune décision technique définitive concernant le framework API n'est encore prise.

FastAPI, Starlette et une implémentation basée sur les dépendances existantes seront évalués avant toute intégration.

Résultat

Bloc : En cours
Chantiers terminés : 0
Chantiers prévus : 3

Historique des décisions
ID	Décision	État
D01-001	Conserver le moteur ForgeCode comme cœur central	Validée
D01-002	Conserver la CLI existante	Validée
D01-003	Utiliser une API locale comme interface de communication	À confirmer techniquement
D01-004	Utiliser SSE pour le streaming	À étudier
D01-005	Réutiliser les mécanismes de sandbox	Validée
Prochaine étape

Réaliser le chantier 01 : audit détaillé des points d'entrée et des interfaces publiques existantes.
