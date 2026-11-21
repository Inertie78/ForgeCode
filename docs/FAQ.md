# FAQ — ForgeCode

10 questions fréquentes.

---

## 1. Ça marche sans GPU ?

**Oui.** ForgeCode fonctionne entièrement sur CPU. Un GPU accélère
seulement llama.cpp et sentence-transformers. Pour installer le
support GPU :

```bash
pip install "forgecode[gpu]"
```

Sans GPU, utilise Ollama (CPU) ou des modèles GGUF quantifiés.

---

## 2. Faut-il Ollama ?

**Non, mais c'est recommandé.** ForgeCode supporte 4 backends :
Ollama, llama.cpp, Transformers, vLLM. Ollama est le plus simple à
installer et à utiliser :

```bash
# Installer Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Télécharger un modèle
ollama pull deepseek-coder

# Installer l'extra ForgeCode
pip install "forgecode[ollama]"
```

Si tu n'as pas Ollama, tu peux utiliser llama.cpp
(`pip install "forgecode[llama-cpp]"`) ou Transformers (défaut).

---

## 3. Comment ajouter un modèle ?

1. **Avec Ollama** :
   ```bash
   ollama pull mon-modele
   ```
2. **Éditer `config/settings.json`** :
   ```json
   {
     "model_provider": "ollama",
     "default_model": "mon-modele"
   }
   ```
3. **Vérifier** :
   ```bash
   forgecode doctor
   # Backend LLM : ollama — modèle : mon-modele
   ```

---

## 4. Où sont stockés les logs ?

- **Logs ForgeCode** : `logs/forgecode.log` (rotation 10 MB × 5)
- **Logs de sécurité** : `logs/security.jsonl` (JSON lines)
- **Niveau** : `INFO` par défaut, configurable via `FORGECODE_LOG_LEVEL`

```bash
tail -f logs/forgecode.log
```

---

## 5. Comment activer la mémoire long-terme ?

```bash
# 1. Installer les extras
pip install "forgecode[memory]"

# 2. Activer dans le wizard
forgecode init
# → "Activer la mémoire long-terme ?" → oui

# 3. Vérifier
forgecode doctor
# Mémoire : chromadb disponible
```

La mémoire stocke les faits et préférences entre deux sessions. Voir
`docs/MEMORY.md`.

---

## 6. Comment utiliser SBERT ?

SBERT (sentence-transformers) est utilisé pour le **ranking
sémantique** des fichiers de contexte et pour la **mémoire long-terme**.

```bash
# Installer
pip install "forgecode[semantic]"

# Vérifier
forgecode doctor
# Extras : Présents : semantic — absents : ranking
```

Le premier appel télécharge un modèle (~80 MB). Utilise
`forgecode memory download-model` pour pré-télécharger.

---

## 7. Comment contribuer ?

1. Fork le repo : https://github.com/Inertie78/ForgeCode
2. Crée une branche : `git checkout -b feat/ma-fonctionnalite`
3. Code + tests : `make test`
4. Pre-commit : `pre-commit run --all-files`
5. Commit (un commit atomique par chantier)
6. Pull request

Voir `docs/TESTING.md` pour les conventions de test et
`docs/ROADMAP.md` pour les blocs ouverts.

---

## 8. Comment lancer les tests ?

```bash
# Tests rapides (développement)
make test
# ou
pytest -q

# Suite complète
make test-all

# Tests d'intégration (lents)
make integration
```

Voir `docs/TESTING.md` pour les détails (marqueurs, xdist,
gc-steward).

---

## 9. Comment packager ?

```bash
# Build wheel + sdist
python -m build

# Vérifier
twine check dist/*

# Installer le wheel
pip install dist/forgecode-0.8.6-py3-none-any.whl
```

Voir `docs/INSTALL.md` pour les méthodes d'installation.

---

## 10. Quel est le roadmap ?

ForgeCode suit 4 vagues :

- **Vague A** ✅ — Finalisation du cœur (blocs 6, 7, 8, 9)
- **Vague B** ✅ — Consolidation produit (blocs 10, 15, 24, 30)
- **Vague D** — Autonomie de haut niveau (blocs 31, 32, 33, 34)
- **Vague C** — Extensions optionnelles (backlog)

Prochaine étape : **Vague D** (autonomie).

Voir `docs/ROADMAP.md` pour les détails.
