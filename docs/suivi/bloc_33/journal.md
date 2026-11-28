### D30 — `outcome: Literal["success", "failure"]`

**Motivation agentique** : `outcome` sera lu par le futur `AutonomousPlanner`
pour pondérer le rappel. Un `str` libre (`"sucess"`, `"partial"`) casse
silencieusement le filtre `if record.outcome == "success"` → l'agent
réapprend les mêmes échecs sans le voir. Le `Literal` déplace la
détection d'erreur du runtime (coûteuse : un cycle raté) vers la
construction (gratuite).

**Décision** : `Literal["success", "failure"]`, validé dans
`__post_init__`.

### D30-bis — `plan_to_dict` doit produire du JSON-compatible pur

**Motivation** : découverte en écrivant `test_serialize_deserialize_roundtrip`
(33b). `plan_to_dict` utilisait `dataclasses.asdict`, qui **préserve les
tuples**. `plan_from_dict` exige `list` pour `steps`. Le round-trip
`plan_to_dict` → `plan_from_dict` était **cassé depuis le bloc 31**,
jamais détecté car les deux fonctions n'avaient jamais été testées
ensemble (l'une servait au logging, l'autre recevait du JSON brut).

**Décision** : `plan_to_dict` réécrit avec `_step_to_dict` qui convertit
explicitement `tuple → list` pour `files`, `symbols`, `depends_on`.
Test de non-régression `test_plan_to_dict_is_json_compatible` dans
`tests/core/planning/test_plan.py` (json.dumps + roundtrip).

**Leçon** : un couple serialize/deserialize **doit** avoir un test de
round-trip. Sinon, l'un peut dériver sans que l'autre le sache.

### D31 — `plan_from_dict` existant (bloc 31)

Pas de `dict_to_plan` à créer : `plan_from_dict` existe déjà, avec
validation structurelle complète (`validate_plan`).

### D32 — `compute_fingerprint` : hash des `(path, size, mtime_ns)` des `*.py`

**Motivation** : fingerprint = identité structurelle du projet au
moment de l'exécution. Pas de git (ChromaDB doit marcher hors git),
pas de lecture de contenu (coût I/O). Hash tronqué 16 hex.

**Voir D32-v2** (révision après test).

### D32-v2 — `compute_fingerprint` : hash du **contenu** des `*.py`

**Motivation** : `test_compute_fingerprint_changes_on_content_change`
a révélé que `mtime_ns` n'est **pas fiable** comme discriminant. Sur
tmpfs (et parfois ext4 selon montage), deux écritures rapides
partagent le même `mtime_ns` → **faux positif de rappel** (l'agent
applique un plan qui a réussi sur un code différent, en croyant que
c'est le même). C'est le pire mode de défaillance pour de la mémoire
procédurale.

**Décision** : hash SHA256 du **contenu** de chaque `*.py`, combiné
en SHA256 tronqué 16 hex. Coût : ~5-10 ms pour 500 fichiers (~1 Mo),
négligeable devant un appel LLM (500 ms - 5 s). `remember` est appelé
une fois par itération, pas par étape.

**Voir L11-bis** (leçon générale).

### D33 — Plan en `metadata["plan_json"]` (sérialisation compacte)

**Motivation** : le contrat `VectorStore` (bloc 7) a été **étendu
puis reverté** — le fake `FakeCollection` du bloc 7 est la
spécification exécutable du contrat, on ne le change pas pour un
besoin du bloc 33. Option A revisitée :

- `Plan` sérialisé via `plan_to_dict` (D30-bis), puis `json.dumps`
  avec `separators=(",", ":")` (compact)
- Stocké dans `metadata["plan_json"]`
- Taille bornée par `MAX_PLAN_STEPS=10` (~2-4 Ko mesuré)
- Garde-fou `_MAX_PLAN_JSON_BYTES = 7500` : `remember` lève
  `ProceduralMemoryError` si dépassement (pas de troncature
  silencieuse)

**Rétrocompatible à 100 %** avec le bloc 7 — pas de patch, pas de
risque de régression.

**Voir L14** (limite).

### D34 — `timestamp: str` ISO 8601 UTC

`datetime.now(timezone.utc).isoformat()`. Triable lexicographiquement
(= chronologiquement), sérialisable Chroma natif, cohérent logs.
**Ne pas** utiliser `utcnow()` (naïf, déprécié Python 3.12).

### D35 — `record_id = sha256(objective \0 fingerprint \0 timestamp)[:16]`

Déterministe, testable, idempotent (re-`remember` = upsert). `forget(id)`
prend **notre** ID, pas l'ID interne Chroma. 16 hex = 64 bits, collision
à ~2^32 records — un store agentique local ne dépasse pas 10^5.

### D36 — Tests avec fake `client_factory` en mémoire (D-VS-2)

Pas de mock ChromaDB, pas d'`EphemeralClient` en unitaire. Le fake du
bloc 7 calcule une **vraie** distance cosinus (pas un fake qui retourne
n'importe quoi). Idem pour l'embedder : `model_factory` injecté
(D-EMB-2), vecteur déterministe dérivé de `hashlib.sha256(text)`.

**Leçon D28-bis** : un fake est un contrat. Patcher un producteur
sans patcher son fake est un D28 bis.

### D37 — `deserialize_plan_record` enveloppe `PlanError` en `PlanRecordError`

Corruption de données (JSON invalide, `plan_from_dict` qui lève) →
`PlanRecordError` avec `record_id` dans le message (actionnable,
traçable).

### D38 — `files_touched` sérialisé en JSON string

Chroma metadata plat (`str | int | float | bool`). `tuple[str, ...]`
sérialisé en `json.dumps(list(...))`, désérialisé avec validation
type `list[str]`.

### D39 — `embedder` injecté (pas d'instanciation interne)

Cohérent D25 bloc 33a. Partage de l'embedder entre `ProceduralMemory`
et `MemoryRetriever` → économie mémoire critique pour un assistant
local (SBERT ~80 Mo).

### D40 — `recall(objective, k=3)` sans filtre `outcome`

Design spéculatif refusé (D6 bloc 32). Ajout quand `AutonomousPlanner`
l'exigera. **L9**.

### D41 — `recall` skip les records corrompus, `get` lève

Asymétrie volontaire :

- `recall` cherche **parmi** plusieurs → skip + log + compteur
  (`_corrupted_count`, exposé via `stats()`)
- `get` cherche **un** record précis → échec dur

Un record corrompu ne doit pas priver l'agent des autres. Un humain
qui demande un record précis mérite une erreur.

### D42 — Pas de TTL/pruning en 33b

Pas de consommateur, pas de design. **L12**.

### D43 — `ProceduralMemory` ne calcule pas le fingerprint

`compute_fingerprint(workspace)` est public, appelé par le bridge qui
a déjà le `workspace`. Le fingerprint doit être **cohérent entre
exécution et mémorisation** (race condition réelle dans un système
async). `remember` ne valide pas la cohérence — **L13**.

### D44 — `get(record_id)` public

Vraie API manquante pour le futur CLI `forge memory show <id>`.
Évite le `SLF001` en test. Voir D41 pour l'asymétrie avec `recall`.

---

## Leçons D28-bis / D28-ter / D28-quater

### D28-bis — Un fake est un contrat

Patcher un producteur sans patcher son fake (ou sans vérifier le
contrat du fake) est un D28 bis. `VectorStore.search` étendu avec
`include_documents` → `FakeCollection.query()` du bloc 7 sans
`include` → 9 tests cassés. Vérifier les tests qui consomment la
méthode étendue **avant** de livrer.

### D28-ter — Ne jamais faire confiance à un chemin de résumé

Le résumé bloc 33a disait `src/forgecode/core/memory/`, le repo dit
`src/forgecode/memory/`. Un import faux = 4 tests cassés + 20 min de
debug. Vérifier l'arborescence réelle par `ls` / `grep` avant d'écrire
un import.

### D28-quater — Un helper référencé doit exister

`_make_valid_plan`, `_read_metadata`, `_make_record(**kwargs)` :
trois occurrences dans cette session. Le pattern « référencer sans
vérifier » coûte 1 itération de debug à chaque fois. Vérification
(`grep`, 2 s) négligeable devant debug (20 min). Définir inline ou
vérifier l'existence.

---

## Limites assumées (L9-L15)

- **L9** — `recall` sans filtre `outcome` (D40). Reporté au bloc où
  un consommateur l'exige.
- **L10** — `remember`/`recall`/`forget` `async` alors que
  `VectorStore`/`SentenceEmbedder` sont sync. Exécution séquentielle
  aujourd'hui ; prépare un futur `run_in_executor` ou embedder async.
- **L11** — `touch` sans modification change le fingerprint → record
  orphelin non rappelable. Acceptable : mieux vaut rater un rappel
  que d'en faire un faux.
- **L11-bis** — `mtime_ns` n'est **pas** fiable comme discriminant de
  contenu. Dépend du filesystem (tmpfs = ms, ext4 = ns). Hash du
  contenu ou rien (D32-v2).
- **L12** — Pas de TTL/pruning en 33b. La collection peut grossir
  sans borne. Dette consciente (D42).
- **L13** — `remember` ne valide pas que le fingerprint correspond
  au workspace actuel. Responsabilité de l'appelant (le bridge, D43).
- **L14** — `plan_json` bornée par `_MAX_PLAN_JSON_BYTES=7500`.
  Migration vers `document` si dépassement (bloc dédié, patch fake
  du bloc 7 inclus, cf. D28-bis).
- **L15** — `PlanRecordError` levée à l'écriture si
  `_MAX_PLAN_JSON_BYTES` dépassé, pas à la lecture.

---

## Chronologie mise à jour

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 1. Gate sémantique (33a) | **terminé** | HEAD `39fd885` |
| — | 2. ProceduralMemory (33b) | **terminé** | HEAD `<nouveau>`, 3339 tests |

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | 33a + 33b |
| LOC ajoutées | ~700 (33b : 2 sources, 2 tests, patch `plan.py`) |
| Tests ajoutés | 35 (9 `test_plan_record` + 17 `test_procedural` + 1 régression `plan.py` + 8 divers) |
| Commits | 1 (33b) + 1 (docs) |
