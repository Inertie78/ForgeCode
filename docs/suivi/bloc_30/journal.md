# Bloc 30 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 30.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-21 | 1. Wizard init | ✅ terminé | 4 étapes, JSON, 7 tests |
| 2026-11-21  | 2. Diagnostic doctor | ✅ terminé | — |
| — | 3. Exemples de projets | à démarrer | — |
| — | 4. Docs utilisateur | à démarrer | — |

---

## Décisions prises en cours de route

- **Pas de choix LLM dans le wizard** : le backend et le modèle sont
  gérés par `config/settings.json` et `config/models.json`. Le wizard
  ne fait que workspace / mémoire / confirmations.
- **Format JSON** (pas YAML) : zéro dépendance, stdlib suffit.
- **`typer.Exit` au lieu de `return int`** : Typer ne propage pas les
  codes de retour entiers, il faut lever `typer.Exit(code=...)`.

---

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées | — |
| Tests ajoutés | — |
| Commits | — |
