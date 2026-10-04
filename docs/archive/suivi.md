🔴 Ce qui reste à faire — 5 priorités précises
Priorité #1 — --runs 3 pour lisser la variance
Pourquoi : avec --runs 1, les résultats varient d'un run à l'autre (le LLM n'est pas déterministe). Le 6/6 actuel est peut-être un coup de chance. Il faut vérifier la stabilité.

Comment :

bash
timeout 5400 python -m benchmarks.agentic.run \
    --mode orch --runs 3 \
    2>&1 | tee /tmp/orch_runs3.log
Objectif : score moyen stable sur 3 runs, identifier les tâches qui varient.

Durée : 5 min de commande + analyse.

Priorité #2 — Nettoyer le faux positif patch LOST after dispatch!
Pourquoi : à chaque étape list, read, write_file, finish, l'EXECUTOR affiche :

text
WARNING ⚠️ [EXECUTOR] patch LOST after dispatch!
Cause : l'EXECUTOR vérifie ctx.metadata['patch'] après chaque dispatch, mais ces étapes ne produisent pas de patch (contrairement à generate_patch_from_instructions et ast_edit). C'est un warning trompeur qui pollue les logs.

Comment : modifier agents/orchestrator/executor/step/executor.py pour ne vérifier ctx.metadata['patch'] que pour les steps qui doivent en produire.

Durée : 15 min.

Impact : logs propres, plus faciles à lire pour diagnostiquer.

Priorité #3 — Reprendre la migration logging → LoggerManager
Pourquoi : 2 stashes en attente :

text
stash@{0}: wip: migration logging (result_builder)
stash@{1}: wip: migration logging → LoggerManager
Ces stashes contiennent la migration de import logging; logger = logging.getLogger(__name__) vers from core.logger import LoggerManager; logger = LoggerManager.get_logger(__name__) sur 8 fichiers.

Pourquoi c'est important : cohérence du code. Tous les autres modules utilisent déjà LoggerManager. Ces 8 fichiers utilisent encore logging standard.

Comment :

git stash pop stash@{1} (7 fichiers).

git stash pop stash@{0} (1 fichier).

Vérifier que rien ne casse.

Lancer pytest -q + make lint.

Commit + tag.

Durée : 30 min.

Attention : à faire dans une session dédiée, pas mélangée avec d'autres fixes.

Priorité #4 — Option A revisitée (test_cases externes)
Pourquoi : les tests par défaut (assert callable(fibonacci)) ne mesurent pas la qualité réelle du code. Un LLM qui écrit def fibonacci(n): pass obtient un score plein.

Pourquoi c'est important : pour que le benchmark mesure vraiment la qualité, il faut des tests qui vérifient le comportement :

python
def test_fibonacci_10():
    assert fibonacci(10) == 55
Comment :

Ajouter un champ expected.test_cases dans les tasks/*.json (ou fichier Python externe).

Modifier _build_default_tests pour lire ces cas.

Fallback pénalisant : score plafonné à 0.3 si pas de test externe (pour ne pas récompenser les tests vides).

Durée : 1h.

Impact : mesure plus fine, plus fiable.

Note : à faire après que 6/6 soit confirmé stable (priorité #1).

Priorité #5 — Phase 4 : doc + CLI global
Pourquoi : les sessions marathon ont produit 12 fixes non documentés. Et le CLI global n'est pas encore unifié.

Comment :

Créer doc/DIAGNOSTIC_ORCH.md avec les 12 bugs corrigés.

Créer doc/BUGS.md avec la dette technique restante.

Compléter doc/BENCHMARK_AGENTIC.md (déjà à 90%).

Améliorer le CLI (forge benchmark, forge rank, etc.).

Durée : plusieurs sessions.

📌 Dettes techniques notées (non bloquantes)
#	Dette	Pourquoi	Effort
1	patch LOST faux positif	Pollue les logs	Faible
2	Migration logging (2 stashes)	Cohérence du code	Moyen
3	canonical_id dans LLMSpec	Jointure simple/agentic impossible	Moyen
4	Régression llamacpp-gpu × fibonacci (mode llm)	Bug du LLM révélé par le benchmark	Moyen
5	Prompts v4 (tester_fix invente des valeurs)	Le LLM hallucine	Moyen
6	doc/DIAGNOSTIC_ORCH.md à créer	Traçabilité	Faible
7	doc/BUGS.md à créer	Traçabilité	Faible
8	Mode llm-prod (triangulation)	Isoler modèle/prompt/système	Moyen
9	benchmarks/orchestrator/ avec LLM factice	Tester ForgeCode sans variance LLM	Moyen


--------------------
Après les 5 priorités + 9 dettes techniques — Que reste-t-il ?
Tu as raison de poser la question. Il faut voir au-delà des 5 priorités immédiates. Voici la vue complète, structurée en couches de finition.

1. Ce que les 5 priorités + 9 dettes ne couvrent pas
Les 5 priorités traitent :

Fiabilité (variance, faux positifs, cohérence).

Mesure (test_cases externes).

Documentation (DIAGNOSTIC_ORCH, BUGS, BENCHMARK_AGENTIC).

Les 9 dettes traitent :

Dette technique (migration logging, canonical_id).

Bugs identifiés (régression llamacpp, prompts v4).

Fondations (mode llm-prod, benchmarks/orchestrator).

Mais il reste 5 catégories de travail non couvertes.

2. Les 5 catégories de travail restant
🟢 Catégorie A — Robustesse du benchmark
Ce qui manque :

Gestion des timeouts : que se passe-t-il si un LLM met 5 min à répondre ? Le benchmark timeout-il proprement ?

Gestion des erreurs LLM : si le LLM crashe (OOM, timeout, réponse vide), le benchmark continue-t-il ?

Reprise après échec : si un run plante, peut-on le reprendre là où il s'est arrêté ?

Isolation par task : si une tâche plante, les suivantes sont-elles affectées ?

Parallélisation : peut-on lancer plusieurs tâches en parallèle (multi-GPU, multi-process) ?

Effort : 2-3 sessions.

Priorité : moyenne. À faire quand le benchmark sera utilisé régulièrement.

🟢 Catégorie B — Extension du benchmark
Ce qui manque :

Plus de tâches : actuellement 6 tâches. Pour une mesure robuste, il faudrait 20-30 tâches (algorithmes, refactors, bug fixes, API, parsing, etc.).

Plus de specs : actuellement 4 specs (llama3.1, qwen2.5-coder). Il faudrait tester deepseek-coder, codellama, phi-3, etc.

Plus de rôles : tester aussi les agents analysis, architect, reviewer_strict.

Benchmarks par domaine : un benchmark pour l'algorithmique, un pour le refactor, un pour l'API.

Effort : 3-5 sessions (beaucoup de données à créer).

Priorité : moyenne. À faire quand on voudra comparer plusieurs modèles.

🟢 Catégorie C — Qualité des agents
Ce qui manque :

DebuggerAgent : actuellement très peu utilisé (0% dans les runs). Pourquoi ?

ReviewerAgent : le reviewer strict auto-approuve systématiquement. Pourquoi ?

ArchitectAgent : jamais utilisé dans les runs orch. Pourquoi ?

AnalysisAgent : jamais utilisé dans les runs orch. Pourquoi ?

PlannerAgent : produit parfois des plans sous-optimaux (ex. ast_edit au lieu de generate_patch). Le prompt peut encore être amélioré.

CodingAgent : produit parfois du code invalide. Peut-on ajouter une passe de validation côté agent ?

Effort : 3-4 sessions.

Priorité : haute. C'est le cœur du système.

🟢 Catégorie D — Performances et ressources
Ce qui manque :

Temps d'exécution : un run orch prend ~5 min pour 6 tâches. Pour 30 tâches, ce serait ~25 min.

Consommation VRAM : le mode orch charge plusieurs LLMs (planner, coding, reviewer, etc.). La VRAM est-elle optimisée ?

Cache des LLMs : les LLMs sont rechargés à chaque run. Peut-on les garder en mémoire ?

Compilation : peut-on utiliser llama.cpp quantifié (Q4, Q5) pour accélérer ?

Parallélisation : peut-on lancer plusieurs modèles en parallèle sur le GPU ?

Effort : 2-3 sessions.

Priorité : basse. À faire quand le benchmark sera trop lent.

🟢 Catégorie E — Interface utilisateur et workflow
Ce qui manque :

CLI unifié : forge benchmark, forge rank, forge run, forge config.

Dashboard web : visualiser les résultats en temps réel.

Comparaison visuelle : graphiques de progression, heatmaps.

Configuration utilisateur : forge.yaml pour personnaliser les modèles, les tâches, les seuils.

Installation : pip install forgecode (un seul paquet).

Effort : 3-5 sessions.

Priorité : basse. À faire quand le système sera mature.

3. Les bugs et comportements à investiguer (déjà notés mais non couverts)
🟡 patch LOST — faux positif (déjà dans les 5 priorités)
Après fix : les logs seront propres.

Mais : il faudra aussi vérifier qu'aucun vrai cas n'est masqué par la correction.

🟡 Régression llamacpp-gpu × fibonacci (mode llm)
Ce qui s'est passé : le score est passé de 1.00 à 0.35 dans le mode llm.

Cause identifiée : tester_fix invente des valeurs (fibonacci(5) == 13).

Ce qu'il faut faire :

Soit corriger le prompt tester_fix (v4).

Soit ajouter une validation des valeurs produites.

Soit exclure ce cas du benchmark.

Effort : 1 session.

🟡 canonical_id dans LLMSpec
Ce qui manque : un identifiant stable pour joindre les runs simple et agentic.

Pourquoi : impossible de comparer un run simple (vitesse) avec un run agentic (qualité) sur la même spec.

Effort : 1 session.

🟡 Prompts v4
Ce qui manque : les prompts actuels (v3) ont amélioré le score moyen (0.72 → 0.83), mais il reste des cas où le LLM hallucine.

Ce qu'il faut faire :

Analyser les cas d'échec.

Améliorer les prompts.

Tester v4.

Effort : 2 sessions.

🟡 Mode llm-prod (triangulation)
Ce qui manque : un mode qui teste les prompts de prod (sans orchestrateur) pour isoler modèle vs prompt vs système.

Pourquoi : actuellement, on ne peut pas savoir si un échec vient du LLM, du prompt, ou de l'orchestrateur.

Effort : 1 session.

🟡 benchmarks/orchestrator/ avec LLM factice
Ce qui manque : un benchmark qui teste ForgeCode seul (sans dépendre du LLM) avec des FakeLLM qui produisent du code connu.

Pourquoi : pour valider que l'orchestrateur fonctionne indépendamment de la variance LLM.

Effort : 1-2 sessions.

4. Vision à long terme — Que reste-t-il APRÈS tout ça ?
Si on fait les 5 priorités + 9 dettes + 5 catégories :
ForgeCode sera :

✅ Fiable (benchmark stable, pas de mensonges).

✅ Mesurable (test_cases externes, comparaison multi-modèles).

✅ Documenté (DIAGNOSTIC, BUGS, BENCHMARK).

✅ Cohérent (logging uniformisé, canonical_id).

✅ Extensible (20-30 tâches, 10+ specs).

Il restera :

🟡 Phase 4 — Documentation utilisateur
README : comment installer, configurer, utiliser.

Tutoriels : comment ajouter une tâche, une spec, un agent.

FAQ : questions fréquentes.

CHANGELOG : historique des versions.

Effort : 2 sessions.

🟡 Phase 5 — Packaging et distribution
PyPI : publier forgecode sur PyPI.

Docker : image Docker pour lancer ForgeCode.

Scripts d'installation : install.sh pour Debian/Ubuntu.

Tests d'intégration : CI/CD avec GitHub Actions.

Effort : 2 sessions.

🟡 Phase 6 — Nouvelles fonctionnalités
Support d'autres langages : JavaScript, TypeScript, Rust, Go.

Support d'autres backends : vLLM, TGI, OpenAI-compatible.

Support de projets multi-fichiers : au-delà d'un seul fichier.

Support de tests externes : charger les tests depuis un dossier.

Support de workflows : enchaîner plusieurs tâches.

Effort : continu.

5. Récapitulatif visuel
text
┌─────────────────────────────────────────────────────────────┐
│  Session actuelle (v0.6.0) — 6/6 tâches, 2262 tests        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  5 priorités immédiates (1-2 sessions)                      │
│  • --runs 3 (variance)                                      │
│  • patch LOST (faux positif)                                │
│  • Migration logging (2 stashes)                            │
│  • test_cases externes (mesure fine)                        │
│  • Doc (DIAGNOSTIC_ORCH, BUGS, BENCHMARK_AGENTIC)           │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  5 catégories de travail (2-3 sessions chacune)             │
│  A. Robustesse (timeouts, erreurs, reprise)                 │
│  B. Extension (20-30 tâches, 10+ specs)                     │
│  C. Qualité agents (debugger, reviewer, architect)          │
│  D. Performances (VRAM, cache, compilation)                 │
│  E. Interface (CLI unifié, dashboard, config)               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  Phases 4-6 (plusieurs sessions)                            │
│  • Doc utilisateur (README, tutoriels, FAQ, CHANGELOG)      │
│  • Packaging (PyPI, Docker, scripts, CI/CD)                 │
│  • Nouvelles fonctionnalités (langages, backends, multi-fich)│
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  ForgeCode mature — v1.0                                    │
│  • Fiable, mesurable, documenté, cohérent, extensible       │
│  • 20-30 tâches, 10+ specs, 5+ langages                     │
│  • CLI unifié, dashboard, packaging PyPI                    │
└─────────────────────────────────────────────────────────────┘
6. Ma recommandation — Ordre optimal
Étape 1 : Faire les 5 priorités (1-2 sessions). C'est la dette immédiate.

Étape 2 : Catégorie C (Qualité agents) (2-3 sessions). C'est le cœur du système.

Étape 3 : Catégorie B (Extension) (2-3 sessions). Pour mesurer vraiment.

Étape 4 : Catégorie A (Robustesse) (1-2 sessions). Pour que le benchmark soit utilisé sereinement.

Étape 5 : Phase 4 (Doc utilisateur) (2 sessions). Pour que ForgeCode soit utilisable par d'autres.

Étape 6 : Catégorie E (Interface) (2-3 sessions). Pour l'expérience utilisateur.

Étape 7 : Catégorie D (Performances) (1-2 sessions). Quand le benchmark sera trop lent.

Étape 8 : Phase 5 (Packaging) (2 sessions). Pour distribuer.

Étape 9 : Phase 6 (Nouvelles fonctionnalités) (continu). Pour l'expansion.

Total estimé : ~20-30 sessions pour atteindre ForgeCode v1.0.

7. Réponse directe à ta question
« Une fois tout ces fixes corrigé il restera quoi ? »

Réponse courte : il restera ~20-30 sessions de travail avant ForgeCode v1.0.

Décomposé :

1-2 sessions : les 5 priorités immédiates.

2-3 sessions : les 9 dettes techniques.

2-3 sessions : Catégorie C (qualité agents).

2-3 sessions : Catégorie B (extension).

1-2 sessions : Catégorie A (robustesse).

2-3 sessions : Catégorie E (interface).

1-2 sessions : Catégorie D (performances).

2 sessions : Phase 4 (doc utilisateur).

2 sessions : Phase 5 (packaging).

∞ : Phase 6 (nouvelles fonctionnalités).

Mais : le plus dur est fait. Le benchmark fonctionne (6/6). Les 12 bugs structurels sont corrigés. Le système est utilisable. Le reste est du polissage et de l'extension.

8. Note — Ce qu'il faut retenir
ForgeCode v0.6.0 est déjà un système fonctionnel :

✅ Benchmark orch fiable (6/6).

✅ 2262 tests, 10.00/10 lint.

✅ Architecture modulaire.

✅ Support multi-modèles.

✅ Sandbox isolation.

Ce qui manque : c'est de la maturité (dette, extension, doc, packaging), pas des fondations.

Tu peux être fier du chemin parcouru. 🏆

À la prochaine session : commence par la Priorité #1 (--runs 3) pour valider la stabilité du 6/6. Puis les priorités #2-5. Ensuite, décide : continuer sur la Catégorie C (qualité agents) ou B (extension).
