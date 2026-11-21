# Bloc 30 — Chantier 2 : Diagnostic `forgecode doctor`

**Statut** : ✅ terminé
**Durée estimée** : 3h
**Dépendances** : chantier 1

---

## Objectif

Créer la commande `forgecode doctor` : un diagnostic de
l'environnement (Python, dépendances, modèles LLM, workspace,
mémoire, permissions).

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Sortie : tableau Rich avec statut par check |
| 2 | Code retour : 0 si tout OK, 1 si au moins un check rouge |
| 3 | Checks : Python, venv, dépendances, LLM, workspace, mémoire, permissions |
| 4 | `--json` pour sortie machine |
| 5 | Aucun check ne modifie l'état
| 6 | `--json` : sortie pure sur stdout, logs Rich sur stderr ||

---

## Checks

1. **Python** : version >= 3.11 (3.12 non testé, warn si >= 3.13)
2. **Venv** : un venv actif ?
3. **Dépendances runtime** : importables
4. **Extras optionnels** : semantic / memory / ranking présents ?
5. **Backend LLM** : ollama répond ? GGUF existe ?
6. **Workspace** : accessible, non vide
7. **Mémoire** : ChromaDB initialisable
8. **Permissions** : `SandboxManager` opérationnel

---

## Livrables

### Fichiers à créer

**`src/forgecode/cli/commands/doctor.py`**

Contenu :

- `doctor(json_output: bool = False) -> None`
- `CheckResult` : dataclass frozen (`name`, `status`, `message`)
- `_check_python()`, `_check_venv()`, `_check_runtime_deps()`,
  `_check_extras()`, `_check_llm()`, `_check_workspace()`,
  `_check_memory()`, `_check_permissions()`
- `_render_rich(results)`, `_render_json(results)`
- `contextlib.redirect_stdout(sys.stderr)` en mode `--json`

**`tests/cli/commands/test_doctor.py`**

Tests :

- tous les checks exécutés
- Python version détectée
- venv détecté / absent
- workspace inexistant → rouge
- sortie JSON valide
- code retour cohérent
- aucun effet de bord

### Fichiers à modifier

**`src/forgecode/cli/app.py`**

- ajouter `app.command(name="doctor")(cmd_doctor.doctor)`

**`src/forgecode/cli/commands/__init__.py`**

- exporter `doctor`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/cli/app.py`
2. `src/forgecode/cli/commands/__init__.py`
3. `src/forgecode/cli/commands/version.py`
4. `src/forgecode/core/config.py`
5. `src/forgecode/core/constants.py`
6. `src/forgecode/sandbox/manager.py`

---

## Commit cible

```
feat(cli): add forgecode doctor (environment diagnostics)
```

---

## Critères de validation

- [ ] `doctor.py` créé
- [ ] 8 checks implémentés
- [ ] Sortie Rich + JSON
- [ ] `--json` : stdout ne contient que du JSON (pas de logs Rich)
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
