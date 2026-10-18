# Bloc 7 — Chantier 0 : Config mémoire

**Statut** : ✅ terminé
**Durée réelle** : ~45 min
**Dépendances** : aucune (démarrage du bloc 7)

---

## Objectif

Créer `memory/config.py` : la configuration de la mémoire long-terme,
chargée depuis `config/memory.json` avec fallback sur les défauts.
Précède tous les autres chantiers — ils la consomment.

---

## Décisions actées

| # | Décision |
|---|----------|
| D-CONFIG-1 | Pas de flag `enabled` / `disabled_by_user`. L'activation est un état runtime (`MemoryStatus`, chantier 2/3), pas un paramètre de config. |
| D-CONFIG-2 | `vector_store_path` par défaut = `platformdirs.user_data_dir("forgecode") / "memory"`. Pas sous `PROJECT_ROOT` (survit à `rm -rf` / `git clean -fdx`). Pas synchronisé (Chroma n'est pas multi-process safe). |
| D-CONFIG-3 | Seuls les chemins absolus et `~` sont acceptés. Un chemin relatif lève `MemoryConfigError` (fail-fast). |
| D-CONFIG-4 | `platformdirs>=4` ajouté aux dépendances **core** (pas en extra). |

---

## Livrables

### Fichiers créés

- **`src/forgecode/memory/config.py`** — `MemoryConfig` (frozen dataclass), `MemoryConfigError`, `load_memory_config()` (cached)
- **`tests/memory/test_config.py`** — 19 tests

### Fichiers modifiés

- **`pyproject.toml`** — `platformdirs>=4` dans `dependencies`

---

## Validation

- [x] `MemoryConfig` sans flag d'activation
- [x] Chemin XDG par défaut, hors `PROJECT_ROOT`
- [x] Chemins relatifs → `MemoryConfigError`
- [x] 19 tests verts
- [x] Suite complète : 2906 passed (2838 + 68)
- [x] Pre-commit 8/8

---

## Commit

```
feat(memory): MemoryConfig (XDG default, no activation flag, fail-fast on relative path)
```

---

## Journal

Décisions D-CONFIG-1 à 4 actées. Voir `journal.md`.
