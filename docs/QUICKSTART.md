# Quickstart — ForgeCode en 5 minutes

Ce guide te fait démarrer avec ForgeCode en 3 commandes.

## Prérequis

- Python 3.11+
- Un terminal

## 1. Installer

```bash
pip install forgecode
```

Avec les extras recommandés (mémoire + ranking sémantique) :

```bash
pip install "forgecode[memory,ranking]"
```

## 2. Initialiser un projet

```bash
cd mon-projet
forgecode init
```

Le wizard te guide en 4 étapes :

1. **Workspace** — dossier de travail (défaut : `workspace/`)
2. **Mémoire long-terme** — activer ChromaDB + SBERT (défaut : non)
3. **Confirmations** — demander avant chaque action risquée (défaut : oui)
4. **Résumé** — confirmer et écrire `.forgecode/config.json`

Mode non-interactif :

```bash
forgecode init --yes
```

## 3. Vérifier et démarrer

```bash
# Diagnostic de l'environnement
forgecode doctor

# Chat interactif
forgecode chat
```

C'est tout. Tu es prêt.

## Prochaines étapes

- **`docs/USER_GUIDE.md`** — guide complet (chat, mémoire, sandbox, agents)
- **`examples/`** — 3 projets d'exemple prêts à l'emploi
- **`docs/INSTALL.md`** — installation détaillée (extras, pipx, source)
- **`docs/FAQ.md`** — questions fréquentes

## Désinstaller

```bash
pip uninstall forgecode
```
