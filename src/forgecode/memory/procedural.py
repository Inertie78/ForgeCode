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
  Le contrat ``VectorStore`` (bloc 7) est **intouché** — le fake
  ``FakeCollection`` du bloc 7 est la spécification exécutable de
  ce contrat, on ne le change pas pour un besoin du bloc 33.
- **D36** : tests via fake ``client_factory`` en mémoire (D-VS-2
  du bloc 7). Pas de mock ChromaDB, pas d'``EphemeralClient`` en
  unitaire.
- **D39** : ``embedder`` injecté (partage avec ``MemoryRetriever``,
  économie mémoire critique pour un assistant local).
- **D41** : ``recall`` skip les records corrompus, compte, log.
- **D43** : ``ProceduralMemory`` ne calcule **pas** le
  fingerprint — l'appelant le fournit dans ``PlanRecord``.

Limites assumées :

- **L9** : ``recall`` sans filtre ``outcome`` (reporté au bloc
  où un consommateur l'exige).
- **L10** : ``remember``/``recall``/``forget`` sont ``async``
  alors que ``VectorStore`` et ``SentenceEmbedder`` sont sync.
  Exécution séquentielle aujourd'hui ; prépare un futur
  ``run_in_executor`` ou embedder async.
- **L11** : ``touch`` sans modification change le fingerprint →
  record orphelin non rappelable. Acceptable : mieux vaut rater
  un rappel que d'en faire un faux.
- **L12** : pas de TTL/pruning en 33b. La collection peut
  grossir sans borne. Dette consciente.
- **L13** : ``remember`` ne valide pas que le fingerprint
  correspond au workspace actuel. Responsabilité de l'appelant
  (le bridge).
- **L14** : ``plan_json`` bornée par ``MAX_PLAN_STEPS``.
  Migration vers ``document`` si dépassement (bloc dédié, patch
  fake inclus).
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

from forgecode.core.embedding import SentenceEmbedder
from forgecode.memory.plan_record import (
    PlanRecord,
    PlanRecordError,
    deserialize_plan_record,
    serialize_plan_record,
)
from forgecode.memory.vector_store import VectorStore

_logger = logging.getLogger(__name__)

_COLLECTION_NAME: str = "procedural_plans"
_SRC_SUBDIR: str = "src/forgecode"

# Marge de sécurité sous la limite metadata ChromaDB (~8 Ko).
# Mesurée empiriquement : un plan à 10 étapes avec des descriptions
# courtes fait ~2-4 Ko en JSON compact. Si on dépasse 7500 octets,
# c'est un signal qu'un plan anormalement gros a été construit —
# on préfère une erreur explicite à une troncature silencieuse.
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

    Contrairement à une approche ``(path, size, mtime_ns)``, le hash
    porte sur le **contenu** : robuste aux fichiers de même taille
    mais de contenu différent, indépendant de la granularité
    ``mtime_ns`` du filesystem (tmpfs = coarse).

    Coût : lecture des ``*.py`` (~1 Mo pour 500 fichiers),
    ~5-10 ms. Négligeable devant un appel LLM (D32-v2).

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
            config=MemoryConfig(
                vector_store_collection="procedural_plans",
            ),
        )
        memory = ProceduralMemory(store=store, embedder=embedder)

        record = PlanRecord(
            objective="add a test for foo",
            plan=plan,
            files_touched=("tests/test_foo.py",),
            outcome="success",
            project_fingerprint="a1b2c3d4e5f60718",
            timestamp=now_utc_iso(),
        )
        await memory.remember(record)
        similar = await memory.recall("add a unit test", k=3)
    """

    def __init__(
        self,
        store: VectorStore,
        embedder: SentenceEmbedder,
    ) -> None:
        """Injecte les dépendances (D39).

        Args:
            store: ``VectorStore`` configuré sur la collection
                ``procedural_plans`` (D2). Un warning est loggé si
                la collection diffère — c'est probablement une
                erreur de configuration côté appelant.
            embedder: ``SentenceEmbedder`` pour l'embedding des
                objectifs (D3).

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

        L'embedding est calculé sur ``record.objective`` (D3 bloc 33),
        pas sur le plan. Le plan va dans ``metadata["plan_json"]``
        (D33), sérialisé compact.

        Args:
            record: Le record à persister.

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

    async def recall(self, objective: str, k: int = 3) -> list[PlanRecord]:
        """Rappelle les ``k`` records les plus similaires à ``objective``.

        Les records corrompus sont **skippés** et comptés (D41) : un
        record corrompu ne doit pas priver l'agent des autres.
        ``stats()`` expose le compteur.

        Args:
            objective: Objectif requête (embedding SBERT, D3).
            k: Nombre de résultats (``>= 1``).

        Returns:
            Liste de ``PlanRecord`` triée par similarité décroissante
            (distance croissante). Vide si la collection est vide ou
            si tous les hits sont corrompus.

        Raises:
            ValueError: si ``objective`` est vide ou ``k < 1``.
            ProceduralMemoryError: si l'embedding ou la recherche
                échoue.
        """
        if not objective or not objective.strip():
            raise ValueError("objective must be non-empty")
        if k < 1:
            raise ValueError(f"k must be >= 1, got {k}")

        try:
            vectors = self._embedder.embed([objective])
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to embed recall query: {exc}"
            ) from exc

        try:
            hits = self._store.search(vectors[0], top_k=k)
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to search procedural memory: {exc}"
            ) from exc

        records: list[PlanRecord] = []
        for hit in hits:
            try:
                records.append(
                    self._record_from_metadata(hit.id, hit.metadata)
                )
            except PlanRecordError as exc:
                _logger.warning(
                    "skipping corrupted record %r: %s", hit.id, exc
                )
                self._corrupted_count += 1
        return records

    async def get(self, record_id: str) -> PlanRecord | None:
        """Récupère un record par son ``record_id`` (D44).

        Contraste avec ``recall`` : ``get`` lève si le record est
        corrompu (l'appelant a demandé *ce* record précis), tandis
        que ``recall`` skip (l'appelant cherche *parmi* plusieurs).
        Asymétrie volontaire, documentée.

        Args:
            record_id: Notre ID déterministe (``PlanRecord.record_id``).

        Returns:
            Le ``PlanRecord``, ou ``None`` s'il n'existe pas.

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

        Args:
            record_id: Notre ID déterministe (``PlanRecord.record_id``).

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
        """Nombre de records persistés.

        Raises:
            ProceduralMemoryError: si le comptage échoue.
        """
        try:
            return self._store.count()
        except Exception as exc:
            raise ProceduralMemoryError(
                f"failed to count records: {exc}"
            ) from exc

    async def stats(self) -> dict[str, int]:
        """Statistiques d'observabilité (D41).

        Returns:
            ``{"total": <count>, "corrupted_seen": <n>}``. Le
            compteur ``corrupted_seen`` est cumulatif sur la durée
            de vie de l'instance (pas remis à zéro par ``recall``).
        """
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

__all__ = [
    "ProceduralMemory",
    "ProceduralMemoryError",
    "compute_fingerprint",
]
