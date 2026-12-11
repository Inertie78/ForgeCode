Chantier 02 — Conception de l'architecture API

Bloc : 01
Statut : PENDING
Priorité : CRITIQUE

1. Objectif

Définir une couche API locale qui expose les fonctionnalités ForgeCode aux applications clientes.

2. Technologie
aiohttp.
Python asyncio.
JSON.
HTTP REST.
SSE pour le streaming.

FastAPI n'est pas retenu par défaut afin de réutiliser aiohttp déjà présent dans les dépendances obligatoires.

3. Architecture cible
text
api/
├── server.py
├── app.py
├── lifecycle.py
├── dependencies.py
├── session.py
├── streaming.py
├── middleware/
│   ├── authentication.py
│   ├── errors.py
│   └── logging.py
├── routes/
│   ├── health.py
│   ├── chat.py
│   ├── agents.py
│   ├── models.py
│   ├── workspace.py
│   └── events.py
└── schemas/
    ├── requests.py
    ├── responses.py
    └── events.py

4. Principes
Le serveur ne doit pas contenir la logique agentique.
Les routes appellent des services dédiés.
Les services utilisent les interfaces publiques de ForgeCode.
Les sessions sont isolées.
Les erreurs sont normalisées.
Le streaming ne bloque pas la boucle asyncio.
Les ressources sont initialisées une seule fois lorsque leur cycle de vie le permet.
5. Endpoints envisagés
Méthode	Endpoint	Fonction
GET	/api/v1/health	Santé du serveur
GET	/api/v1/models	Modèles disponibles
POST	/api/v1/chat	Conversation
GET	/api/v1/events/{id}	Événements SSE
POST	/api/v1/agents/run	Exécution d'un agent
POST	/api/v1/tasks/run	Tâche autonome
POST	/api/v1/tasks/{id}/cancel	Annulation
GET	/api/v1/workspace	Informations workspace

Ces endpoints constituent une proposition initiale. Leur contrat définitif dépendra de l'audit du chantier 01.

6. Sécurité
Écoute sur 127.0.0.1 par défaut.
Authentification par jeton local.
Validation des chemins workspace.
Contrôle des opérations sensibles.
Limitation des requêtes.
Aucun accès arbitraire aux fichiers.
Aucun endpoint d'exécution shell non protégé.
7. Critères d'acceptation
Architecture documentée.
Responsabilités clairement séparées.
Cycle de vie documenté.
Endpoints identifiés.
Sécurité définie.
Compatibilité Core vérifiée.
8. Livrable

architecture_api.md et diagramme architectural.
