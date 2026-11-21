# Bloc 30 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 30.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-21 | 1. Wizard init | ✅ terminé | 4 étapes, JSON, 7 tests |
| 2026-11-21 | 2. Diagnostic doctor | ✅ terminé | 8 checks, Rich + JSON pur, 8 tests |
| 2026-11-21 | 3. Exemples de projets | ✅ terminé | 3 exemples, 19 fichiers |
| 2026-11-21 | 4. Docs utilisateur | ✅ terminé | QUICKSTART, USER_GUIDE, FAQ |

---

## Décisions prises en cours de route

- **Pas de choix LLM dans `init`** : géré par `config/settings.json`
- **Format JSON** (pas YAML) : zéro dépendance
- **`--json` pur** dans `doctor` : logs Rich sur stderr, JSON sur stdout
- **Exemples à la racine** (`examples/`) : cohérent avec le standard Python
- **Pas de `.forgecode/config.json` dans les exemples** : l'utilisateur
  apprend `forgecode init` en le lançant

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | ~15h |
| LOC ajoutées | ~1500 |
| Tests ajoutés | 15 |
| Commits | 4 |
