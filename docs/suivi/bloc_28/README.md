# Bloc 28 — Self-Improve Workflow (assisté, contrôlé)

**Statut** : design only — activation conditionnelle après vague B
**Objectif** : permettre à ForgeCode de s'améliorer lui-même sur des
tâches bien spécifiées, avec review humaine obligatoire
**Durée estimée** : 20h (à confirmer à l'activation)
**Dépendances** : blocs 6, 7, 8, 10, 15, 24, 30 (vague A + vague B)

---

## Statut particulier

Ce bloc est hors vague (ni A, ni B, ni C au sens habituel).

C'est un document de design :

- L'idée est capturée ici pour ne pas la perdre
- Les décisions ne seront validées qu'après la vague B
- Aucun chantier ne sera démarré avant cette validation
- Le périmètre peut changer (l'architecture aura évolué)

Règle d'activation : ne pas ouvrir ce bloc tant que :

- [ ] Vague A terminée (blocs 6, 7, 8, 9)
- [ ] Vague B terminée (blocs 10, 15, 24, 30)
- [ ] ForgeCode installable (`pip install -e .` fonctionne)
- [ ] Infrastructure de test solide (bloc 15 livré)
- [ ] Décision explicite de l'utilisateur

---

## Concept

Permettre à ForgeCode de travailler sur son propre code dans un
workflow contrôlé :

```
1. Une tâche est spécifiée dans docs/suivi/bloc_X/chantier_Y.md
2. ForgeCode lit la spec + le code existant (contexte)
3. ForgeCode propose un patch
4. Tests + linters valident (bloc 15)
5. Review humaine obligatoire (toi)
6. Commit si accepté, feedback sinon
```

Ce n'est PAS de l'autonomie complète. C'est de l'assistance
efficace avec garde-fous.

---

## Ce que ce bloc apporte

### Gains attendus

- Vitesse : ForgeCode fait 50–70% du travail sur tâches ciblées
- Cohérence : un pipeline reproductible pour l'auto-amélioration
- Traçabilité : chaque tentative est loggée, reviewable
- Sécurité : rollback automatique si régression détectée

### Ce que ce bloc n'apporte PAS

- ForgeCode ne décide pas quoi améliorer (c'est toi)
- ForgeCode ne valide pas son propre travail (review humaine)
- ForgeCode ne merge pas ses propres patches (commit manuel)

---

## Architecture envisagée (à valider)

```
cli/self_improve/
├── __init__.py
├── workflow.py         # orchestrateur du pipeline
├── spec_reader.py      # lit chantier_Y.md
├── context_builder.py  # construit le contexte projet
├── patch_proposer.py   # appelle ForgeCode en mode auto
├── validator.py        # pytest + lint + xenon
├── reviewer.py         # diff + prompt de review humaine
├── feedback.py         # injecte le feedback dans la prochaine tentative
└── session.py          # persiste l'historique des tentatives
```

---

## Pipeline cible

```
┌─────────────────────────────────────────────────────┐
│ 1. Lire spec (chantier_Y.md)                        │
│ 2. Construire contexte (bloc 6 + 8)                 │
│ 3. Appeler ForgeCode en mode auto                   │
│ 4. Récupérer le patch                               │
│ 5. Appliquer sur branche de travail                 │
│ 6. Lancer tests + lint (bloc 15)                    │
│ 7. Si échec : feedback → retour à l'étape 3         │
│ 8. Si succès : diff → review humaine                │
│ 9. Review acceptée : commit                         │
│ 10. Review refusée : feedback → retour à l'étape 3  │
└─────────────────────────────────────────────────────┘
```

Limite de tentatives : 3 par tâche (configurable).
Au-delà : la main passe à l'humain.

---

## Décisions à trancher à l'activation

| # | Question | Proposition initiale |
|---|----------|---------------------|
| 1 | Branche dédiée par tâche ? | Oui (`self-improve/chantier-X-Y`) |
| 2 | Tests écrits par qui ? | Toi (avant) — évite le biais de complaisance |
| 3 | Limite de tentatives ? | 3 |
| 4 | Rollback auto si régression ? | Oui (via bloc 27 si activé) |
| 5 | Log des tentatives ? | Oui (JSON dans `.forgecode/self-improve/`) |
| 6 | Interface : CLI dédiée ou `forgecode chat` ? | À décider |
| 7 | Faut-il un mode "dry-run" ? | Oui (propose sans appliquer) |
| 8 | Feedback injecté automatiquement ? | Oui (dans le contexte du prochain run) |

---

## Garde-fous

### Obligatoires

- Review humaine : aucun commit automatique
- Branche isolée : jamais sur `master`
- Tests requis : la tâche doit avoir des tests (existants ou à écrire)
- Diff limité : refuser un patch > N LOC (ex : 500)
- Rollback : annuler si régression détectée
- Timeout : couper si > M minutes par tentative

### Recommandés

- Log structuré de chaque tentative
- Détection de boucle : si 2 tentatives produisent le même patch
- Comparaison : montrer les diffs côte à côte (tentative 1 vs 2)

---

## Pistes d'expérimentation (post-activation)

Une fois le pipeline en place, on peut explorer :

1. Métriques : taux de succès par type de tâche
2. Auto-critique : demander au reviewer (agent) de scorer le patch
3. Multi-modèles : essayer plusieurs modèles sur la même tâche
4. Ensemble : combiner 2–3 propositions et choisir la meilleure
5. Apprentissage : se souvenir des échecs passés (bloc 7)

Ces pistes sont indicatives. Elles ne seront évaluées qu'après avoir
mesuré le taux de succès du pipeline de base.

---

## Risques identifiés

| Risque | Mitigation |
|--------|-----------|
| Biais de complaisance (tests générés par ForgeCode) | Tests écrits par l'humain |
| Régression silencieuse | Pre-commit 7/7 + tests + rollback |
| Boucle infinie | Limite de tentatives |
| Corruption du repo | Branche isolée + backup |
| Coût tokens explosif | Budget par tâche (à définir) |
| Confiance excessive | Review humaine obligatoire |

---

## Critères de succès (à l'activation)

Le bloc sera considéré comme réussi si :

- [ ] Le pipeline complet fonctionne de bout en bout
- [ ] Le taux de succès (patch accepté) dépasse 50% sur des tâches ciblées
- [ ] Aucune régression introduite sur 10 tâches consécutives
- [ ] Le temps par tâche est < 30 min (vs 2h manuel)
- [ ] Les logs permettent de comprendre les échecs

Si le taux de succès est < 30%, le bloc sera abandonné.

---

## Décision

À trancher après vague B.

Trois issues possibles :

1. Activer : on démarre les chantiers
2. Reporter : conditions non remplies
3. Abandonner : le taux de succès n'est pas au rendez-vous

Dans tous les cas, ce document reste comme trace de la réflexion.

---

## Historique

- 2026-10-14 : création du document. Concept validé en discussion.
  Statut `design only`. Activation conditionnelle après vague B.
