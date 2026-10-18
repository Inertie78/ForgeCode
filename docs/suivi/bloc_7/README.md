# Bloc 7 — Memory long-terme

**Statut** : en cours (chantier 0 terminé, chantiers 1-5 à démarrer)
**Dépendances** : bloc 6 terminé (`v0.8.7-stable`, 2838 tests)
**Durée estimée totale** : ~10h

---

## Objectif du bloc

Ajouter une mémoire long-terme à ForgeCode : stockage persistant
d'événements agentiques, recherche sémantique top-k, intégration
rétrocompatible dans `MemoryManager`, CLI d'inspection.

---

## Ordre des chantiers

| # | Chantier | Durée | Dépendances | Document |
|---|----------|-------|-------------|----------|
| 0 | Config mémoire | ✅ terminé | — | [chantier_0.md](chantier_0.md) |
| 1 | Embedder local | 1h30 | 0 (non bloquant) | [chantier_1.md](chantier_1.md) |
| 2 | Vector store (ChromaDB) | 2h30 | 0, 1 | [chantier_2.md](chantier_2.md) |
| 3 | MemoryRetriever | 1h30 | 1, 2 | [chantier_3.md](chantier_3.md) |
| 4 | Intégration + CLI | 3h | 0 à 3 | [chantier_4.md](chantier_4.md) |
| 5 | Refactor SBERTRanker | 45 min | 1 | [chantier_5.md](chantier_5.md) |

**Total** : ~10h. Chaque chantier = un commit atomique (L6).

---

## Pourquoi cet ordre

- **0 avant 1-5** : `MemoryConfig` est consommée par les chantiers 1,
  2, 3, 4. La mettre au chantier 4 aurait forcé les chantiers
  précédents à inventer des configs ad-hoc, puis à refactorer.
- **1 avant 2** : `VectorStore` a besoin de connaître la dimension
  des vecteurs (via `SentenceEmbedder.dim`) pour créer sa collection.
  Sans embedder, il faudrait hardcoder `384` = dette immédiate.
- **2 avant 3** : `MemoryRetriever` combine embedder et store. Il ne
  peut pas exister sans les deux.
- **4 après 3** : `MemoryManager` branche le retriever. Il dépend de
  l'API stable du retriever.
- **5 après 1** : le refactor de `SBERTRanker` consomme
  `SentenceEmbedder`. Il ne peut pas être fait avant.

---

## Décisions transverses actées

### Décisions structurantes (chantier 0)

Voir [journal.md](journal.md) pour le détail. Résumé :

- **D-CONFIG-1** : pas de flag d'activation. L'activation est runtime
  (`MemoryStatus`), pas config.
- **D-CONFIG-2** : données sous XDG (`platformdirs`), pas sous le repo.
- **D-CONFIG-3** : chemins relatifs refusés (fail-fast).
- **D-CONFIG-4** : `platformdirs` en dépendance core.

### Décisions par chantier

Chaque chantier a ses propres décisions D-EMB-*, D-VS-*, D-RET-*,
D-MGR-*, D-REF-*. Voir le fichier `chantier_N.md` correspondant.

---

## Contraintes du projet (rappel)

- Fichiers < 500 LOC
- Pylint 10/10
- Pyright 0 erreur
- Xenon 0 bloc C
- Langue doc : français (docstrings Python en anglais)
- Rétrocompatibilité stricte (aucune régression sur les 2906 tests)

---

## Leçons du bloc 6 appliquées

- **L1** : factories injectables pour les tests (pas de GPU, pas de
  disque, pas de réseau).
- **L2** : lazy loading (modèle, client Chroma, retriever).
- **L3** : inversion de dépendance, pas de cycle
  (`manager` ↔ `retrieval`).
- **L4** : asymétrie strict/résilient. `SentenceEmbedder`,
  `VectorStore`, `MemoryRetriever` sont **stricts** (lèvent
  `RuntimeError` si indisponibles). Seul `MemoryManager` est
  **résilient** (WARNING + no-op).
- **L5** : config JSON + dataclass + loader cached (comme
  `RankingConfig`). `MemoryConfig` suit ce pattern.
- **L6** : un chantier = un commit atomique.

---

## Livrables finaux du bloc 7

À la fin, le bloc 7 doit fournir :

- `memory/config.py` — `MemoryConfig` + loader ✅
- `core/embedding.py` — `SentenceEmbedder` (chantier 1)
- `memory/vector_store.py` — `VectorStore` ChromaDB (chantier 2)
- `memory/retrieval.py` — `MemoryRetriever` (chantier 3)
- `memory/manager.py` — `MemoryManager` étendu (chantier 4)
- `cli/memory.py` — CLI `forge memory` (chantier 4)
- `context/ranking/sbert.py` — refactorisé (chantier 5)
- `docs/MEMORY.md` — doc utilisateur finale (fin de bloc 7)
- Tests : ~50 nouveaux tests
- Zéro régression sur les 2906 tests existants

---

## Documents associés

- [journal.md](journal.md) — chronologie + décisions en cours
- [chantier_0.md](chantier_0.md) — config mémoire ✅
- [chantier_1.md](chantier_1.md) — embedder
- [chantier_2.md](chantier_2.md) — vector store
- [chantier_3.md](chantier_3.md) — retriever
- [chantier_4.md](chantier_4.md) — intégration + CLI
- [chantier_5.md](chantier_5.md) — refactor
- `docs/MEMORY.md` — doc utilisateur (fin de bloc 7)
