Chantier 03 — Contrats HTTP, SSE et événements

Bloc : 01
Statut : PENDING
Priorité : HAUTE

1. Objectif

Définir un protocole de communication stable entre l'extension VS Code et le serveur ForgeCode.

2. HTTP

Toutes les réponses utilisent JSON.

Structure d'erreur proposée :

json
{
  "error": {
    "code": "MODEL_UNAVAILABLE",
    "message": "The selected model is unavailable",
    "request_id": "request-id"
  }
}

3. Événements SSE

Types d'événements envisagés :

Événement	Description
message.start	Début de réponse
message.delta	Fragment de texte
message.complete	Réponse terminée
agent.start	Démarrage agent
agent.progress	Progression agent
agent.complete	Agent terminé
plan.created	Plan créé
tool.start	Outil démarré
tool.complete	Outil terminé
patch.proposed	Patch proposé
review.complete	Review terminée
task.error	Erreur
task.cancelled	Annulation
4. Format SSE proposé
text
event: message.delta
data: {"session_id":"abc","text":"Bonjour"}

event: message.complete
data: {"session_id":"abc","finish_reason":"stop"}

5. Exigences
Ordre des événements garanti par exécution.
Identifiant de session.
Identifiant de tâche.
Gestion de la déconnexion cliente.
Gestion de la reconnexion.
Heartbeat.
Événement terminal.
Sérialisation stable.
Versionnement du protocole.
6. Critères d'acceptation
Catalogue des événements défini.
Schémas JSON définis.
Erreurs normalisées.
Gestion des événements terminaux.
Stratégie de reconnexion définie.
Protocole documenté.
7. Livrables
api_contract.md
event_catalog.md
schemas/events.py
