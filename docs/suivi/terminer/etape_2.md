# Prompt — Bloc 2 : CLI Terminal

Tu es un expert Python spécialisé dans les interfaces terminal modernes.

Ta mission est de construire le système CLI de ForgeCode.

Le terminal doit donner une expérience proche de Claude Code.

---

# Architecture

```text
cli/
├── app.py
├── commands.py
├── console.py
├── renderer.py
├── streaming.py
└── panels.py
```

---

# Fonctionnalités attendues

Créer une interface terminal moderne avec :

- chat interactif
- streaming token par token
- couleurs terminal
- historique commandes
- slash commands
- support multiline
- spinner async
- panneaux informations
- affichage outils utilisés

---

# Technologies obligatoires

Utiliser :

- typer
- rich
- textual
- asyncio

---

# Slash commands

Implémenter :

```text
/help
/reset
/files
/context
/models
/memory
/plan
/run
/clear
/exit
```

---

# Streaming

Créer un renderer streaming async.

Le texte doit apparaître token par token.

Créer :

```python
class StreamRenderer:
    pass
```

---

# Console

Créer :

```python
class ForgeConsole:
    pass
```

Fonctionnalités :

- impression stylée
- panels
- erreurs
- markdown terminal
- tables
- prompts utilisateur

---

# Livrables

Tu dois générer :

1. structure complète
2. code complet
3. CLI fonctionnelle
4. commandes slash
5. streaming async
6. rendu Rich
7. gestion erreurs
8. exemples usage

---

# Objectif final

Le terminal doit être :

- rapide
- agréable
- professionnel
- moderne
- inspiré Claude Code/Cursor
