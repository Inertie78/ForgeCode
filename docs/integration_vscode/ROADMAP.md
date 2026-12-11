ROADMAP — Intégration VS Code dans ForgeCode
Objectif

Intégrer ForgeCode dans Visual Studio Code afin de permettre aux développeurs d'utiliser directement leur assistant IA local depuis leur environnement de développement.

L'intégration doit réutiliser au maximum les composants existants de ForgeCode :

Backends Ollama et llama.cpp.
ModelRouter et ModelManager.
AgentOrchestrator.
AutonomousLoop.
Context Engine.
Mémoire procédurale.
Outils de manipulation du code.
Quality Gate.
Sandbox.

L'objectif est de créer une véritable extension VS Code, sans dupliquer le moteur agentique.

Principes d'architecture
ForgeCode reste le moteur central.
VS Code devient une interface utilisateur supplémentaire.
La communication entre VS Code et ForgeCode passe par une API locale.
L'API ne doit pas bloquer le fonctionnement actuel de la CLI.
Les opérations sensibles restent soumises aux permissions et à la sandbox ForgeCode.
L'interface doit prendre en charge le streaming des réponses.
L'architecture doit rester extensible pour accueillir de nouvelles fonctionnalités.
Plan de développement
BLOC 01 — Étude et architecture

Objectif : définir précisément l'intégration sans modifier prématurément le cœur de ForgeCode.

Chantier 01 — Audit de l'existant
Identifier les points d'entrée du moteur.
Identifier les interfaces publiques réutilisables.
Étudier les cycles de vie des agents.
Identifier les dépendances et contraintes asynchrones.
Identifier les composants nécessitant une adaptation.
Chantier 02 — Architecture de communication
Définir le protocole VS Code ↔ ForgeCode.
Étudier les possibilités HTTP et SSE.
Définir les échanges requête/réponse.
Définir le streaming des événements.
Définir la gestion des erreurs et interruptions.
Chantier 03 — Architecture de l'extension
Définir les fonctionnalités de l'extension.
Définir les vues et commandes VS Code.
Définir la gestion des conversations.
Définir la gestion du workspace.
Définir les paramètres utilisateur.
BLOC 02 — API locale ForgeCode

Objectif : fournir une interface de communication indépendante de la CLI.

Chantier 01 — Serveur API
Créer le package API.
Implémenter le serveur local.
Ajouter le démarrage et l'arrêt contrôlés.
Ajouter un endpoint de santé.
Ajouter la configuration du serveur.
Chantier 02 — Sessions et conversations
Créer la gestion des sessions.
Connecter les sessions au moteur de chat existant.
Gérer plusieurs conversations.
Gérer les interruptions.
Gérer les erreurs.
Chantier 03 — Streaming
Implémenter les événements SSE.
Transmettre les réponses progressivement.
Transmettre les événements des agents.
Transmettre les appels d'outils et leurs résultats.
Gérer la déconnexion des clients.
Chantier 04 — Sécurité API
Limiter l'écoute au localhost par défaut.
Ajouter une authentification locale.
Valider les entrées.
Appliquer les permissions ForgeCode.
Empêcher l'accès non autorisé aux fichiers du workspace.
BLOC 03 — Extension VS Code

Objectif : créer une extension fonctionnelle connectée à l'API ForgeCode.

Chantier 01 — Initialisation
Créer le projet d'extension.
Configurer TypeScript.
Configurer le manifeste.
Ajouter les commandes principales.
Ajouter la configuration du serveur ForgeCode.
Chantier 02 — Interface de chat
Créer une Webview.
Ajouter l'interface de conversation.
Afficher les réponses en streaming.
Gérer l'historique.
Gérer les erreurs de connexion.
Chantier 03 — Intégration du workspace
Détecter le workspace actif.
Transmettre son chemin à ForgeCode.
Permettre la sélection de fichiers.
Afficher les fichiers utilisés dans le contexte.
Synchroniser les changements de workspace.
BLOC 04 — Intégration agentique

Objectif : exposer les capacités agentiques de ForgeCode dans VS Code.

Chantier 01 — Chat ReAct
Connecter le chat interactif.
Afficher les actions des agents.
Afficher les observations.
Afficher les résultats des outils.
Chantier 02 — Mode autonome
Exposer AutonomousLoop.
Permettre de définir un objectif.
Afficher les étapes du plan.
Afficher les itérations.
Permettre l'interruption.
Chantier 03 — Agents spécialisés
Exposer Planner.
Exposer Coding.
Exposer Reviewer.
Exposer Debugger.
Afficher les changements de rôle.
Chantier 04 — Mémoire et contexte
Exposer le Context Engine.
Exposer la mémoire procédurale.
Afficher les fichiers pertinents.
Permettre l'activation de recall.
BLOC 05 — Modifications et validation du code

Objectif : permettre de contrôler les modifications proposées par ForgeCode.

Chantier 01 — Visualisation des modifications
Récupérer les diffs.
Afficher les modifications.
Identifier les fichiers concernés.
Proposer une visualisation avant/après.
Chantier 02 — Application des patches
Appliquer les patches via ForgeCode.
Conserver les mécanismes de sauvegarde.
Utiliser le Quality Gate.
Gérer les rejets.
Permettre le rollback.
Chantier 03 — Validation utilisateur
Demander une confirmation lorsque nécessaire.
Afficher les permissions requises.
Présenter les résultats des tests.
Afficher les erreurs et avertissements.
BLOC 06 — Qualité, tests et stabilité

Objectif : garantir la fiabilité de l'intégration.

Chantier 01 — Tests API
Tests unitaires.
Tests d'intégration.
Tests de sessions.
Tests de streaming.
Tests de sécurité.
Chantier 02 — Tests extension
Tests des commandes.
Tests de la Webview.
Tests de connexion.
Tests de workspace.
Tests de reconnexion.
Chantier 03 — Tests bout-en-bout
Chat simple.
Modification d'un fichier.
Refactorisation.
Exécution des tests.
Rollback.
Mode autonome.
Chantier 04 — Performance
Mesurer la latence.
Vérifier la consommation mémoire.
Vérifier les connexions persistantes.
Tester les grands workspaces.
Optimiser le streaming.
BLOC 07 — Packaging et publication

Objectif : préparer une intégration utilisable et distribuable.

Chantier 01 — Packaging Python
Déclarer les dépendances optionnelles.
Vérifier l'installation.
Ajouter les commandes de gestion du serveur.
Vérifier la compatibilité Debian/Ubuntu.
Chantier 02 — Packaging VS Code
Générer le VSIX.
Configurer les métadonnées.
Ajouter la documentation.
Préparer les paramètres par défaut.
Chantier 03 — Documentation
Guide d'installation.
Guide de configuration.
Guide utilisateur.
Guide de dépannage.
Documentation développeur.
Critères de réussite
ForgeCode fonctionne toujours indépendamment depuis sa CLI.
L'extension peut démarrer et arrêter le serveur local.
Les conversations fonctionnent depuis VS Code.
Le streaming fonctionne.
Les agents spécialisés sont accessibles.
Les modifications sont visualisables avant application.
Les permissions et la sandbox sont respectées.
Les tests de régression ForgeCode restent verts.
L'extension peut être installée sous forme de VSIX.
Règles de développement
Un bloc possède un README.md et un journal.md.
Chaque chantier possède son propre README.md.
Plusieurs chantiers peuvent appartenir à un même bloc.
Un chantier doit être validé avant de considérer son bloc terminé.
Les décisions architecturales importantes sont consignées.
Aucun composant existant ne doit être remplacé sans justification.
Chaque modification doit être couverte par des tests adaptés.
État global
Bloc	Description	État
01	Étude et architecture	À faire
02	API locale	À faire
03	Extension VS Code	À faire
04	Intégration agentique	À faire
05	Modifications et validation	À faire
06	Tests et stabilité	À faire
07	Packaging et publication	À faire

Version : 1.0
Projet : ForgeCode
Intégration : Visual Studio Code
