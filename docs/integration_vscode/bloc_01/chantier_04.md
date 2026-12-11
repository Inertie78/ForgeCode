Chantier 04 — Sessions, erreurs et cycle de vie

Bloc : 01
Statut : PENDING
Priorité : HAUTE

1. Objectif

Définir la gestion des sessions conversationnelles, des tâches autonomes et des ressources partagées.

2. Sessions

Une session doit pouvoir contenir :

Identifiant unique.
Historique conversationnel.
Workspace associé.
Modèle sélectionné.
État courant.
Métadonnées.
Tâches associées.
3. Cycle de vie
text
START SERVER
     |
INITIALIZE CORE
     |
READY
     |
CREATE SESSION
     |
EXECUTE TASK
     |
STREAM EVENTS
     |
COMPLETE / ERROR / CANCEL
     |
CLOSE SESSION
     |
SHUTDOWN SERVER

4. Gestion des erreurs

Prévoir les catégories suivantes :

ModelUnavailable.
ModelTimeout.
AgentExecutionError.
WorkspaceError.
PermissionDenied.
SessionNotFound.
TaskCancelled.
InternalServerError.
5. Concurrence

Analyser :

Plusieurs conversations simultanées.
Accès partagé au ModelManager.
Accès au même workspace.
Exécutions autonomes simultanées.
Conflits de modifications.
Annulation d'une tâche.
Libération des ressources GPU.

Le serveur doit contrôler les accès concurrents au GPU et éviter les exécutions incompatibles sur un même workspace.

6. Critères d'acceptation
Cycle de vie documenté.
Sessions isolées.
Gestion des erreurs définie.
Politique de concurrence définie.
Annulation définie.
Nettoyage des ressources défini.
Arrêt propre documenté.
7. Livrable

session_lifecycle.md
