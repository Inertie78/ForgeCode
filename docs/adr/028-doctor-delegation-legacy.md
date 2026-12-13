# ADR-028 : `doctor` délègue à `cli/commands/doctor.py`

**Statut** : ⚠️ Dette v2.0

## Contexte

`doctor` est migré au registre (Étape 3c). Mais sa logique métier
(8 checks + rendu Rich + JSON) fait **~350 lignes**. Refactorer
**pendant** l'unification aurait été un « big bang ».

## Décision

`handlers/doctor.py` **délègue** à `cli/commands/doctor.py`
(import lazy). `cli/commands/doctor.py` **reste** comme module legacy.

## Justification

- **Migration incrémentale** : ADR-008 (pas de big bang).
- **Zéro risque** : `doctor` fonctionne exactement comme avant.
- **Dette documentée** : refactor autonome en v2.0.

## Conséquences

- `cli/commands/doctor.py` reste.
- `handlers/doctor.py` : `from cli.commands.doctor import _check_*, _render_*` (lazy).
- **Dette** : à résorber en v2.0 (`handlers/doctor.py` autonome).
