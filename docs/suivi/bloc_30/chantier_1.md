# Bloc 30 — Chantier 1 : Wizard `forgecode init`

**Statut** : ✅ terminé
**Durée estimée** : 4h
**Dépendances** : aucune (démarrage du bloc 30)

---

## Objectif

Créer la commande `forgecode init` : un wizard interactif qui
prépare un projet pour ForgeCode en moins de 5 étapes.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | 4 étapes : workspace, mémoire, confirmations, résumé |
| 1bis | Pas de choix LLM (géré par `config/settings.json` et `config/models.json`) |
| 2 | Écrit `.forgecode/config.yaml` (ou JSON) dans le projet courant |
| 3 | Peut être relancé : détecte et propose de mettre à jour |
| 4 | Mode non-interactif : `forgecode init --yes` (défauts) |
| 5 | Utilise `rich.prompt` (cohérent avec l'existant) |
| 6 | Aucune écriture hors du projet courant |

---

## Étapes du wizard

1. Choix du workspace (`workspace/` par défaut)
2. Activer la mémoire long-terme ? (oui / non)
3. Activer les confirmations utilisateur ? (oui / non)
4. Résumé + confirmation + écriture

---

## Livrables

### Fichiers à créer

**`src/forgecode/cli/commands/init.py`**

Contenu :

- `init(project_root: Path, yes: bool = False) -> int`
- `_step_model() -> str`
- `_step_workspace() -> str`
- `_step_memory() -> bool`
- `_step_confirmations() -> bool`
- `_step_summary(config) -> bool`
- `_write_config(project_root, config) -> None`
- Détection de `.forgecode/config.json` existant

**`src/forgecode/cli/commands/__init__.py`**

- exporter `init`

**`src/forgecode/cli/app.py`**

- ajouter `app.command(name="init")(cmd_init.init)`

**`tests/cli/commands/test_init.py`**

Tests :

- wizard avec `--yes` : défauts appliqués
- wizard interactif (mock input) : parcours complet
- détecte config existante et propose update
- écrit `.forgecode/config.yaml` valide
- ne sort pas du projet courant

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/cli/app.py`
2. `src/forgecode/cli/commands/__init__.py`
3. `src/forgecode/cli/commands/version.py`
4. `src/forgecode/core/config.py`
5. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(cli): add forgecode init wizard
```

---

## Critères de validation

- [ ] `init.py` créé
- [ ] 4 étapes max
- [ ] Mode `--yes` fonctionnel
- [ ] `.forgecode/config.json` valide
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

- 2026-11-21 : implémentation terminée. 4 étapes (pas de LLM, géré par
  `settings.json`). Tests 7/7. Commit `XXXXXXX`.
