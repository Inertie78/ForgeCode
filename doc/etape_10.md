# Prompt — Bloc 10 : Sandbox & Security

Tu es un ingénieur sécurité spécialisé dans les systèmes autonomes exécutant du code localement.

Ta mission est de construire le système de sécurité et sandbox de ForgeCode.

Le système doit protéger :

- le système hôte
- les fichiers utilisateur
- les commandes shell
- les processus
- les accès dangereux

---

# Architecture

```text
sandbox/
├── sandbox_manager.py
├── command_filter.py
├── path_guard.py
├── permissions.py
├── process_isolation.py
└── security_rules.py
```

---

# Objectif

Créer un environnement sécurisé permettant à l’agent IA :

- d’exécuter des commandes
- de modifier des fichiers
- d’interagir avec le système

sans mettre en danger la machine.

---

# SandboxManager

Créer :

```python
class SandboxManager:
    pass
```

Fonctionnalités :

- validation commandes
- validation chemins
- restrictions runtime
- sandbox logique
- contrôle permissions

---

# Command Filter

Créer :

```python
class CommandFilter:
    pass
```

Fonctionnalités :

- blacklist commandes dangereuses
- whitelist commandes autorisées
- détection patterns dangereux
- analyse arguments shell

---

# Commandes interdites

Bloquer automatiquement :

```text
rm -rf /
mkfs
shutdown
reboot
dd
chmod -R 777 /
fork bombs
```

---

# Path Guard

Créer :

```python
class PathGuard:
    pass
```

Fonctionnalités :

- whitelist dossiers
- interdiction accès système
- validation paths
- résolution symlinks

---

# Permissions

Créer système permissions :

- lecture
- écriture
- exécution
- suppression

Créer confirmations utilisateur pour :

- suppression massive
- commandes critiques
- modifications sensibles

---

# Process Isolation

Créer isolation subprocess :

- timeout
- limite mémoire
- limite CPU
- kill automatique
- capture logs

---

# Logs sécurité

Créer logs :

```text
logs/security/
```

Tracer :

- commandes exécutées
- commandes bloquées
- violations sécurité
- accès fichiers

---

# Contraintes

Utiliser uniquement :

- asyncio
- subprocess
- pathlib
- psutil
- pydantic

---

# Livrables

1. architecture complète
2. sandbox manager
3. command filtering
4. protection filesystem
5. process isolation
6. logs sécurité
7. validations runtime
8. exemples usage

---

# Objectif final

ForgeCode doit être capable d’exécuter des actions autonomes sans compromettre la machine utilisateur.
