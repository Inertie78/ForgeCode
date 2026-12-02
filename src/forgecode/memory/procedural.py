# memory/procedural.py

"""ProceduralMemory — stockage et rappel de plans exécutés.

Persiste des :class:`PlanRecord` dans une collection ChromaDB
dédiée (``procedural_plans``) et les rappelle par similarité
d'objectif (SBERT).

Décisions structurantes (voir docs/suivi/bloc_33/journal.md) :

- **D2 (bloc 33)** : collection dédiée ``procedural_plans``.
  Ne pas mélanger avec les ``facts`` (mémoire sémantique).
- **D3 (bloc 33)** : embedding de l'objectif via SBERT, pas du
  plan entier (le plan est volumineux et non-sémantique).
- **D4 (bloc 33)** : succès ET échecs mémorisés (feedback loop
  pour ``AutonomousPlanner``).
- **D32** : ``compute_fingerprint(workspace)`` hash les
  ``(path, size, mtime_ns)`` des ``*.py`` sous ``src/forgecode/``.
- **D33** : le ``Plan`` sérialisé va dans ``metadata["plan_json"]``
  (sérialisation **compacte**, taille bornée par ``MAX_PLAN_STEPS``).
  Le contrat ``VectorStore`` (bloc 7) est **intouché**.
- **D36** : tests via fake ``client_factory`` en mémoire (D-VS-2
  du bloc 7). Pas de mock ChromaDB, pas d'``EphemeralClient`` en
  unitaire.
- **D39** : ``embedder`` injecté (partage avec ``MemoryRetriever``).
- **D41** : ``recall`` skip les records corrompus, compte, log.
- **D43** : ``ProceduralMemory`` ne calcule **pas** le
  fingerprint — l'appelant le fournit dans ``PlanRecord``.
- **D34.2-02** : ``recall`` accepte ``outcome`` optionnel
  (``Literal["success", "failure"]``), filtre après tri et avant
  troncature. Lève la limite L9 du bloc 33.
- **D34.2-03** : ``build_default_procedural_memory()`` est la
  factory utilisée par la composition root (``components.py``).
  Le bridge ne l'appelle pas directement.
- **D34.2-07** (ce commit) : ``recall`` utilise ``VectorStore.search``
  (l'API réelle), pas ``.query`` — la version précédente aurait
  levé ``AttributeError`` en prod (fake des tests avait ``query``).

Limites assumées :

- **L10** : ``remember``/``recall``/``forget`` sont ``async``
  alors que ``VectorStore`` et ``SentenceEmbedder`` sont sync.
- **L11** : ``touch`` sans modification change le fingerprint →
  record orphelin non rappelable.
- **L12** : pas de TTL/pruning en 33b.
- **L13** : ``remember`` ne valide pas que le fingerprint
  correspond au workspace actuel.
- **L14** : ``plan_json`` bornée par ``MAX_PLAN_STEPS``.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Literal, Any

from forgecode.core.embedding import SentenceEmbedder
from forgecode.memory.plan_record import (
    PlanRecord,
    PlanRecordError,
    deserialize_plan_record,
    serialize_plan_record,
)
from forgecode.memory.vector_store import VectorStore

Outcome = Literal["success", "failure"]

_logger = logging.getLogger(__name__)

_COLLECTION_NAME: str = "procedural_plans"
_SRC_SUBDIR: str = "src/forgecode"

_MAX_PLAN_JSON_BYTES: int = 7500


class ProceduralMemoryError(PlanRecordError):
    """Raised when :class:`ProceduralMemory` cannot perform an
    operation (store unavailable, embedding failure, ...)."""


# ----------------------------------------------------------------------
# FINGERPRINT
# ----------------------------------------------------------------------


def compute_fingerprint(workspace: Path) -> str:
    """Calcule l'empreinte structurelle et textuelle du projet (D32).

    Hash SHA256 tronqué (16 hex) des ``(relpath, sha256(content))``
    triés des ``*.py`` sous ``workspace/src/forgecode/``.

    Args:
        workspace: Racine du workspace.

    Returns:
        Empreinte hex de 16 caractères.

    Raises:
        ProceduralMemoryError: si ``workspace/src/forgecode/``
            est absent ou ne contient aucun ``*.py``.
    """
    src_root = Path(workspace) / _SRC_SUBDIR
    if not src_root.is_dir():
        raise ProceduralMemoryError(
            f"cannot compute fingerprint: {src_root} is not a directory"
        )

    entries: list[tuple[str, str]] = []
    for py_file in sorted(src_root.rglob("*.py")):
        if not py_file.is_file():
            continue
        rel = py_file.relative_to(Path(workspace)).as_posix()
        content_hash = hashlib.sha256(py_file.read_bytes()).hexdigest()
        entries.append((rel, content_hash))

    if not entries:
        raise ProceduralMemoryError(
            f"cannot compute fingerprint: no *.py files under {src_root}"
        )

    payload = "\n".join(f"{path}:{h}" for path, h in entries)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


# ----------------------------------------------------------------------
# PROCEDURAL MEMORY
# ----------------------------------------------------------------------


class ProceduralMemory:
    """Persiste et rappelle des :class:`PlanRecord`.

    Utilisation :

        embedder = SentenceEmbedder()
        store = VectorStore(
            config=MemoryConfig(vector_store_collection="procedural_plans"),
        )
        memory = ProceduralMemory(store=store, embedder=embedder)
        await memory.remember(record)
        similar = await memory.recall("add a unit test", k=3)
    """

    def __init__(
        self,
        store: VectorStore,
        embedder: SentenceEmbedder,
    ) -> None:
        """Injecte les dépendances (D39).

        Raises:
            ProceduralMemoryError: si Chroma n'est pas disponible
                (cohérent D-VS-7 : pas de fallback no-op silencieux).
        """
        if not store.is_available():
            raise ProceduralMemoryError(
                "ProceduralMemory requires ChromaDB: "
                "install with pip install -e '.[vector]'"
            )
        self._store = store
        self._embedder = embedder
        self._corrupted_count: int = 0

        actual_collection = getattr(
            getattr(store, "config", None),
            "vector_store_collection",
            None,
        )
        if (
            actual_collection is not None
            and actual_collection != _COLLECTION_NAME
        ):
            _logger.warning(
                "ProceduralMemory used with collection %r, expected %r (D2)",
                actual_collection,
                _COLLECTION_NAME,
            )

    # ------------------------------------------------------------------
    # ÉCRITURE
    # ------------------------------------------------------------------

    async def remember(self, record: PlanRecord) -> None:
        """Persiste un ``PlanRecord`` (succès ou échec, D4 bloc 33).

        Raises:
            ProceduralMemoryError: si l'embedding, la sérialisation
                ou l'écriture échoue. Si le plan sérialisé dépasse
                ``_MAX_PLAN_JSON_BYTES``, erreur explicite plutôt
                que troncature silencieuse (L14).
        """
        record_id = record.record_id
        try:
            vectors = self._embedder.embed([record.objective])
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to embed objective for record {record_id!r}: "
                f"{exc}"
            ) from exc

        if vectors.shape[0] != 1:
            raise ProceduralMemoryError(
                f"embedder returned {vectors.shape[0]} vectors, "
                f"expected 1"
            )

        plan_json = json.dumps(
            serialize_plan_record(record)["plan"],
            separators=(",", ":"),
        )
        if len(plan_json.encode("utf-8")) > _MAX_PLAN_JSON_BYTES:
            raise ProceduralMemoryError(
                f"plan_json for record {record_id!r} is "
                f"{len(plan_json.encode('utf-8'))} bytes, exceeds "
                f"_MAX_PLAN_JSON_BYTES={_MAX_PLAN_JSON_BYTES} (L14)"
            )

        metadata = {
            "record_id": record_id,
            "objective": record.objective,
            "outcome": record.outcome,
            "project_fingerprint": record.project_fingerprint,
            "timestamp": record.timestamp,
            "failure_reason": record.failure_reason,
            "files_touched_json": json.dumps(
                list(record.files_touched),
                separators=(",", ":"),
            ),
            "plan_json": plan_json,
        }

        try:
            self._store.add(record_id, vectors[0], metadata)
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to persist record {record_id!r}: {exc}"
            ) from exc

        _logger.debug(
            "remembered plan record %s (outcome=%s, fingerprint=%s)",
            record_id,
            record.outcome,
            record.project_fingerprint,
        )

    # ------------------------------------------------------------------
    # LECTURE
    # ------------------------------------------------------------------

    async def recall(
        self,
        objective: str,
        k: int = 3,
        *,
        outcome: Outcome | None = None,
    ) -> list[PlanRecord]:
        """Rappelle les ``k`` records les plus similaires à ``objective``.

        Les records corrompus sont **skippés** et comptés (D41) : un
        record corrompu ne doit pas priver l'agent des autres.
        ``stats()`` expose le compteur.

        Args:
            objective: Objectif requête (embedding SBERT, D3).
            k: Nombre de résultats (``>= 1``).
            outcome: Si non-``None``, ne garde que les records dont
                ``record.outcome == outcome`` (D34.2-02). Le filtre
                s'applique **après** le tri par similarité et **avant**
                la troncature à ``k`` — sinon ``k`` serait imprévisible.

        Returns:
            Liste de ``PlanRecord`` triée par similarité décroissante
            (distance croissante). Vide si la collection est vide, si
            tous les hits sont corrompus, ou si le filtre ``outcome``
            ne retient aucun record.

        Raises:
            ValueError: si ``objective`` est vide ou ``k < 1``.
            ProceduralMemoryError: si l'embedding ou la recherche échoue.
        """
        self._validate_recall_args(objective, k)
        vector = self._embed_recall_query(objective)
        over_fetch = k if outcome is None else k * 3
        records = self._search_and_rebuild(vector, over_fetch)
        return self._filter_and_truncate(records, outcome, k)

    @staticmethod
    def _validate_recall_args(objective: str, k: int) -> None:
        """Valide les arguments de ``recall`` (D34.2-02)."""
        if not objective or not objective.strip():
            raise ValueError("objective must be non-empty")
        if k < 1:
            raise ValueError(f"k must be >= 1, got {k!r}")

    def _embed_recall_query(self, objective: str) -> Any:
        """Embed l'objectif de requête (D3). Lève ``ProceduralMemoryError``."""
        try:
            vectors = self._embedder.embed([objective])
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to embed recall query: {exc}"
            ) from exc
        if vectors.shape[0] != 1:
            raise ProceduralMemoryError(
                f"embedder returned {vectors.shape[0]} vectors, expected 1"
            )
        return vectors[0]

    def _search_and_rebuild(
        self, vector: Any, over_fetch: int
    ) -> list[PlanRecord]:
        """Cherche ``over_fetch`` hits et reconstruit les ``PlanRecord``.

        Skip les records corrompus (D41) et incrémente
        ``_corrupted_count``. D34.2-07 : utilise ``VectorStore.search``
        (pas ``.query``).
        """
        try:
            hits = self._store.search(vector, top_k=over_fetch)
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to search procedural store: {exc}"
            ) from exc

        records: list[PlanRecord] = []
        for hit in hits:
            try:
                records.append(
                    self._record_from_metadata(hit.id, hit.metadata)
                )
            except PlanRecordError as exc:
                self._corrupted_count += 1
                _logger.warning(
                    "skipping corrupted procedural record %r: %s",
                    hit.id,
                    exc,
                )
        return records

    @staticmethod
    def _filter_and_truncate(
        records: list[PlanRecord],
        outcome: Outcome | None,
        k: int,
    ) -> list[PlanRecord]:
        """Applique le filtre ``outcome`` puis tronque à ``k``.

        D34.2-02 : filtre **après** reconstruction, **avant** troncature
        (sinon ``k`` serait imprévisible).
        """
        if outcome is not None:
            records = [r for r in records if r.outcome == outcome]
        return records[:k]

    async def get(self, record_id: str) -> PlanRecord | None:
        """Récupère un record par son ``record_id`` (D44).

        Contraste avec ``recall`` : ``get`` lève si le record est
        corrompu (l'appelant a demandé *ce* record précis), tandis
        que ``recall`` skip (l'appelant cherche *parmi* plusieurs).
        Asymétrie volontaire, documentée.

        Raises:
            ValueError: si ``record_id`` est vide.
            ProceduralMemoryError: si la lecture du store échoue.
            PlanRecordError: si le record existe mais est corrompu.
        """
        if not record_id:
            raise ValueError("record_id must be non-empty")
        try:
            hit = self._store.get(record_id)
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to get record {record_id!r}: {exc}"
            ) from exc
        if hit is None:
            return None
        return self._record_from_metadata(record_id, hit.metadata)

    async def forget(self, record_id: str) -> None:
        """Supprime un record par son ``record_id`` (notre ID, D35).

        No-op silencieux si le record n'existe pas (cohérent
        ``VectorStore.delete``).

        Raises:
            ValueError: si ``record_id`` est vide.
            ProceduralMemoryError: si la suppression échoue.
        """
        if not record_id:
            raise ValueError("record_id must be non-empty")
        try:
            self._store.delete(record_id)
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to delete record {record_id!r}: {exc}"
            ) from exc

    async def count(self) -> int:
        """Nombre de records persistés."""
        try:
            return self._store.count()
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to count records: {exc}"
            ) from exc

    async def stats(self) -> dict[str, int]:
        """Statistiques d'observabilité (D41)."""
        total = await self.count()
        return {
            "total": total,
            "corrupted_seen": self._corrupted_count,
        }

    # ------------------------------------------------------------------
    # INTERNES
    # ------------------------------------------------------------------

    def _record_from_metadata(
        self, record_id: str, metadata: dict
    ) -> PlanRecord:
        """Reconstruit un ``PlanRecord`` depuis les métadonnées Chroma.

        Le champ ``plan_json`` (string JSON compacte, D33) est parsé
        puis désérialisé via ``plan_from_dict``. En cas d'échec,
        ``PlanRecordError`` (D41) — l'appelant décide skip vs fail.
        """
        try:
            plan_data = json.loads(metadata["plan_json"])
            files = json.loads(metadata["files_touched_json"])
            payload = {
                "objective": metadata["objective"],
                "plan": plan_data,
                "files_touched": files,
                "outcome": metadata["outcome"],
                "project_fingerprint": metadata["project_fingerprint"],
                "timestamp": metadata["timestamp"],
                "failure_reason": metadata.get("failure_reason", ""),
            }
            return deserialize_plan_record(record_id, payload)
        except PlanRecordError:
            raise
        except Exception as exc:
            raise PlanRecordError(
                f"corrupted plan record {record_id!r}: {exc}"
            ) from exc


# ----------------------------------------------------------------------
# FACTORY (D34.2-03)
# ----------------------------------------------------------------------


def build_default_procedural_memory() -> ProceduralMemory:
    """Construit une ``ProceduralMemory`` avec les deps par défaut.

    Séparé du bridge et de l'orchestrateur : la composition root
    (``components.py``) est le seul appelant en prod (D34.2-03).
    Peut lever ``ImportError`` / ``MemoryConfigError`` si les deps
    optionnelles manquent ; l'appelant est responsable de dégrader
    (warning + ``None``).

    Returns:
        Une instance prête à l'emploi, configurée sur la collection
        ``procedural_plans`` (D2).

    Raises:
        ImportError: si ``sentence-transformers`` ou ``chromadb``
            est absent.
        ProceduralMemoryError: si ``VectorStore`` est indisponible
            ou si la collection est mal configurée.
    """
    from forgecode.memory.config import MemoryConfig

    store = VectorStore(
        config=MemoryConfig(vector_store_collection=_COLLECTION_NAME),
    )
    embedder = SentenceEmbedder()
    return ProceduralMemory(store=store, embedder=embedder)


__all__ = [
    "Outcome",
    "ProceduralMemory",
    "ProceduralMemoryError",
    "build_default_procedural_memory",
    "compute_fingerprint",
]
