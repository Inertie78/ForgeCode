BLOC 01 — Étude et architecture
Objectif

Étudier l'architecture actuelle de ForgeCode et définir les bases techniques de son intégration dans Visual Studio Code.

Ce bloc est exclusivement consacré à l'analyse, aux décisions architecturales et à la préparation de l'implémentation.

Aucune modification structurelle importante du moteur ForgeCode ne doit être réalisée sans justification préalable.

Chantiers
Chantier 01 — Audit de l'existant

Étudier les composants existants :

forgecode.models
forgecode.core
forgecode.chat
forgecode.agents
forgecode.memory
forgecode.sandbox
forgecode.tools

Identifier les interfaces publiques réutilisables et les dépendances entre composants.

Chantier 02 — Architecture de communication

Définir comment l'extension communiquera avec ForgeCode.

Étudier :

HTTP pour les commandes.
SSE pour les événements et le streaming.
Gestion des sessions.
Gestion des erreurs.
Gestion des interruptions.
Chantier 03 — Architecture de l'extension

Définir l'organisation de l'extension VS Code :

Extension TypeScript.
Webview de conversation.
Gestion des commandes.
Gestion du workspace.
Configuration de ForgeCode.
Gestion du cycle de vie du serveur.
Contraintes
Python 3.11 minimum.
Compatibilité avec les installations existantes.
Pas de dépendance obligatoire à FastAPI avant validation de son utilité.
Réutilisation du moteur agentique.
Conservation de la CLI.
Respect des mécanismes de sécurité existants.
Livrables
Audit technique.
Schéma d'architecture.
Protocole de communication.
Décisions techniques documentées.
Spécifications des blocs suivants.
Validation du bloc

Le bloc sera considéré comme terminé lorsque :

Les interfaces réutilisables sont identifiées.
Les responsabilités de chaque composant sont définies.
Le protocole de communication est spécifié.
L'architecture de l'extension est définie.
Les risques techniques sont identifiés.
État

Statut : À faire

Voir journal.md pour le suivi des travaux.
