# VS Code Setup — Continue + Ollama

Guide d'installation de l'assistant IA local dans VS Code.

**Machine cible** : Debian 12, Ryzen 5 7600X, RTX 3060 12 Go, 61 Go RAM.
**Objectif** : assistant IA dans VS Code, 100% local, sans copier-coller.

---

## Prérequis

- VS Code installé
- Ollama installé et fonctionnel (`ollama --version`)
- ~10 Go de VRAM disponible sur les 12 Go

---

## 1. Installation des modèles Ollama

```bash
# Chat (raisonnement / code)
ollama pull qwen2.5-coder:14b

# Autocomplete (ultra-rapide, spécialisé FIM)
ollama pull qwen2.5-coder:1.5b

# Embeddings (obligatoire pour @codebase)
ollama pull nomic-embed-text

# Vérification
ollama list
```

**Note** : `nomic-embed-text` est **obligatoire** pour que `@codebase`
fonctionne. Sans lui, les requêtes de contexte projet retournent du vide.

---

## 2. Installation de l'extension Continue

1. Ouvre VS Code
2. `Ctrl+Shift+X` → Extensions
3. Cherche **Continue** (éditeur : Continue.dev)
4. Installe
5. Au premier lancement, sélectionne **"Local"** (détecte Ollama)

---

## 3. Configuration `config.yaml`

Continue lit un fichier `~/.continue/config.yaml`.

### Créer le fichier

```bash
mkdir -p ~/.continue
nano ~/.continue/config.yaml
```

### Contenu

```yaml
name: ForgeCode Config
version: 1.0.0
schema: v1

models:
  # Chat principal (14B)
  - name: Qwen Coder 14B
    provider: ollama
    model: qwen2.5-coder:14b
    roles:
      - chat
    defaultCompletionOptions:
      contextLength: 8192

  # Autocomplete (1.5B, spécialisé FIM)
  - name: Qwen Coder 1.5B
    provider: ollama
    model: qwen2.5-coder:1.5b
    roles:
      - autocomplete
    autocompleteOptions:
      debounceDelay: 350
      maxPromptTokens: 1024

  # Embeddings (@codebase)
  - name: Nomic Embed
    provider: ollama
    model: nomic-embed-text
    roles:
      - embed
```

### Points importants

| Champ | Valeur | Pourquoi |
|-------|--------|----------|
| `roles: [chat]` | Modèle de conversation | Panneau Chat Continue |
| `roles: [autocomplete]` | Modèle FIM | Suggestions inline au Tab |
| `roles: [embed]` | Modèle d'embeddings | Indexation `@codebase` |
| `debounceDelay: 350` | Délai avant suggestion | Évite les appels inutiles |
| `maxPromptTokens: 1024` | Budget autocomplete | Plus léger = plus rapide |
| `contextLength: 8192` | Fenêtre contexte chat | Exploite les 12 Go VRAM |

**Alternative chat** : remplace `qwen2.5-coder:14b` par
`deepseek-coder-v2:16b` si tu préfères. **Ne charge pas les deux**
en même temps (9-10 Go + 1 Go autocomplete + 0.3 Go embeddings ≈ 11 Go).

---

## 4. Vérification

### Étape A — Test Ollama

```bash
# Vérifier que le service répond
curl http://localhost:11434/api/tags

# Modèles chargés
ollama ps
```

### Étape B — Test Chat

1. Ouvre le panneau Continue (`Ctrl+L`)
2. Tape : `Écris une fonction Python qui calcule la factorielle`
3. La réponse doit streamer depuis `qwen2.5-coder:14b`

### Étape C — Test Autocomplete

1. Crée un fichier `.py`
2. Tape `def fibonacci(n):` puis Entrée
3. Après ~350ms, du texte grisé apparaît
4. **Tab** pour accepter

**Si rien ne s'affiche** :

- Vérifie `"editor.inlineSuggest.enabled": true` dans les settings VS Code
- Vérifie qu'aucune autre extension de complétion (Copilot) n'est active
- Logs : `Ctrl+Shift+P` → "Toggle Developer Tools" → Console

### Étape D — Test `@codebase`

1. Dans le chat Continue, tape : `@codebase Comment fonctionne le ContextEngine ?`
2. Continue indexe ton projet (peut prendre plusieurs minutes la première fois)
3. La réponse doit citer des fichiers réels de ton projet

**Si `@codebase` ne retourne rien** : indexation non terminée, ou
`nomic-embed-text` mal configuré.

---

## 5. Optimisation VRAM (important avec 12 Go)

Chat (14B ≈ 9 Go) + Autocomplete (1.5B ≈ 1 Go) + Embeddings (0.3 Go)
≈ **10.3 Go**. Ça tient, mais c'est serré.

**Configurer Ollama pour ne garder qu'un modèle à la fois** :

```bash
sudo systemctl edit ollama
```

Ajoute :

```ini
[Service]
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_KEEP_ALIVE=5m"
```

Puis :

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

**Conséquence** : swap léger entre chat et autocomplete (quelques
secondes au premier appel), mais pas d'OOM.

---

## 6. Raccourcis Continue

| Raccourci | Action |
|-----------|--------|
| `Ctrl+L` | Ouvrir le chat |
| `Ctrl+I` | Édition inline (sélectionner du code, décrire la modif) |
| `Tab` | Accepter une suggestion d'autocomplete |
| `@codebase` | Recherche sémantique dans tout le projet |
| `@fichier.py` | Injecter un fichier spécifique dans le contexte |

---

## 7. Troubleshooting

| Problème | Cause probable | Fix |
|----------|----------------|-----|
| "Model not found" | Tag incorrect dans `config.yaml` | `ollama list` pour vérifier |
| "Connection refused" | Ollama pas démarré | `sudo systemctl start ollama` |
| Autocomplete lent | Modèle trop gros | Utilise `qwen2.5-coder:1.5b` (pas 7B) |
| `@codebase` vide | Embeddings pas configurés | Vérifie `nomic-embed-text` |
| Erreur JSON | Syntaxe YAML invalide | `python3 -c "import yaml; yaml.safe_load(open('$HOME/.continue/config.yaml'))"` |
| VRAM saturée | 2 modèles chargés | `OLLAMA_MAX_LOADED_MODELS=1` |

---

## 8. Ce que ça change pour le workflow

| Avant | Après |
|-------|-------|
| Copier-coller vers chat web | Continue lit le projet directement |
| Pas d'autocomplete | Ghost text inline + Tab |
| Pas de recherche sémantique | `@codebase` cherche dans tout le projet |
| Contexte limité | Indexation locale persistante |

**Ce qu'on garde** : le chat web reste utile pour les **décisions
d'architecture**, les **plans de bloc**, les **revues complexes**.
Continue gère le **quotidien** (chat contextuel, autocomplete,
petites refactos).

---

## 9. Checklist finale

- [ ] Ollama installé et service actif (`systemctl status ollama`)
- [ ] `qwen2.5-coder:14b` pull
- [ ] `qwen2.5-coder:1.5b` pull
- [ ] `nomic-embed-text` pull
- [ ] Continue installé dans VS Code
- [ ] `~/.continue/config.yaml` créé avec les 3 modèles
- [ ] `OLLAMA_MAX_LOADED_MODELS=1` configuré
- [ ] Test chat OK
- [ ] Test autocomplete OK
- [ ] Test `@codebase` OK (indexation terminée)

---

## Historique

- **2026-10-14** : création. Guide d'installation Continue.dev +
  Ollama sur PC fixe (RTX 3060 12 Go).
