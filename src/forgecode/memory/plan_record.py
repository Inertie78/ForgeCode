# memory/plan_record.py

"""PlanRecord — trace immuable d'un plan exécuté (succès ou échec).

Un ``PlanRecord`` capture le résultat d'une itération autonome :
le plan, son issue, les fichiers touchés, une empreinte
structurelle du projet au moment de l'exécution, et un timestamp.

Il est persisté par :class:`ProceduralMemory` (collection ChromaDB
dédiée ``procedural_plans``) pour permettre le rappel par
similarité d'objectif (SBERT).

Décisions structurantes (voir docs/suivi/bloc_33/journal.md) :

- **D30** : ``outcome`` est ``Literal["success", "failure"]``. Un
  ``str`` libre casserait silencieusement le futur filtrage par
  issue dans ``AutonomousPlanner``.
- **D32** : ``project_fingerprint`` = SHA256 tronqué des
  ``(path, size, mtime_ns)`` des ``*.py`` sous ``src/forgecode/``.
  Pas de git, pas de lecture de contenu.
- **D34** : ``timestamp`` ISO 8601 UTC (triable lexicographiquement,
  sérialisable Chroma natif).
- **D35** : ``record_id`` déterministe, dérivé du contenu
  (``sha256(objective \\0 fingerprint \\0 timestamp)[:16]``).
- **D38** : ``files_touched`` (``tuple[str, ...]``, frozen)
  sérialisé en JSON string dans les métadonnées Chroma (plat).
- **D41** : ``deserialize`` lève ``PlanRecordError`` sur données
  corrompues (l'appelant décide skip vs fail).
- **D33** : ``Plan`` sérialisé via ``plan_to_dict`` (bloc 31),
  taille bornée par ``MAX_PLAN_STEPS``. Le champ ``metadata["plan_json"]``
  est stocké **compact** (``separators=(",", ":")``) pour rester
  sous la limite ChromaDB. Pas de ``document`` (contrat
  ``VectorStore`` intouché, bloc 7 stable).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from forgecode.core.exceptions import ForgeCodeError
from forgecode.core.planning.plan import (
    Plan,
    PlanError,
    plan_from_dict,
    plan_to_dict,
)

Outcome = Literal["success", "failure"]

_RECORD_ID_HEX_LEN: int = 16


class PlanRecordError(ForgeCodeError):
    """Raised when a :class:`PlanRecord` is structurally invalid
    or cannot be (de)serialized.

    Wraps :class:`PlanError` (bloc 31) when a corrupted record is
    deserialized (D41).
    """


@dataclass(frozen=True)
class PlanRecord:
    """Trace immuable d'un plan exécuté.

    Attributes:
        objective: L'objectif utilisateur, verbatim.
        plan: Le plan effectivement exécuté.
        files_touched: Chemins workspace-relatifs touchés.
        outcome: ``"success"`` ou ``"failure"`` (D30).
        project_fingerprint: Empreinte structurelle du projet (D32).
        timestamp: ISO 8601 UTC (D34).
        failure_reason: Raison de l'échec (``""`` si succès).
    """

    objective: str
    plan: Plan
    files_touched: tuple[str, ...]
    outcome: Outcome
    project_fingerprint: str
    timestamp: str
    failure_reason: str = ""

    def __post_init__(self) -> None:
        """Valide les invariants (D30, D32, D34, D38, D41)."""
        if not self.objective or not self.objective.strip():
            raise PlanRecordError("objective must be non-empty")
        self._validate_text_field("project_fingerprint", self.project_fingerprint)
        self._validate_text_field("timestamp", self.timestamp)
        if self.outcome not in ("success", "failure"):
            raise PlanRecordError(
                f"outcome must be 'success' or 'failure', got {self.outcome!r}"
            )
        self._validate_outcome_consistency()
        self._validate_files_touched()

    @staticmethod
    def _validate_text_field(name: str, value: str) -> None:
        """Valide qu'un champ texte est non-vide."""
        if not value:
            raise PlanRecordError(f"{name} must be non-empty")

    def _validate_outcome_consistency(self) -> None:
        """Valide la cohérence ``outcome`` ↔ ``failure_reason`` (D30)."""
        if self.outcome == "failure" and not self.failure_reason:
            raise PlanRecordError(
                "failure_reason must be non-empty when outcome='failure'"
            )
        if self.outcome == "success" and self.failure_reason:
            raise PlanRecordError(
                "failure_reason must be empty when outcome='success'"
            )

    def _validate_files_touched(self) -> None:
        """Valide chaque chemin de ``files_touched`` (D38)."""
        for i, path in enumerate(self.files_touched):
            if not isinstance(path, str) or not path:
                raise PlanRecordError(
                    f"files_touched[{i}] must be a non-empty string"
                )
    @property
    def record_id(self) -> str:
        """Identifiant déterministe (D35), dérivé du contenu."""
        payload = (
            f"{self.objective}\x00"
            f"{self.project_fingerprint}\x00"
            f"{self.timestamp}"
        )
        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()[:_RECORD_ID_HEX_LEN]


def now_utc_iso() -> str:
    """Timestamp ISO 8601 UTC (D34). Isolé pour être monkeypatchable."""
    return datetime.now(timezone.utc).isoformat()


def serialize_plan_record(record: PlanRecord) -> dict[str, Any]:
    """Sérialise un ``PlanRecord`` en ``dict`` JSON-compatible.

    Le ``plan`` est sérialisé via :func:`plan_to_dict` (bloc 31).
    Le résultat est destiné à ``metadata["plan_json"]`` (D33).

    **Pas de sérialisation JSON ici** : c'est le rôle de
    ``ProceduralMemory`` (qui choisit ``separators=(",", ":")``).
    Cette fonction retourne un ``dict`` Python pur, testable
    indépendamment du format de transport.
    """
    return {
        "objective": record.objective,
        "plan": plan_to_dict(record.plan),
        "files_touched": list(record.files_touched),
        "outcome": record.outcome,
        "project_fingerprint": record.project_fingerprint,
        "timestamp": record.timestamp,
        "failure_reason": record.failure_reason,
    }


def deserialize_plan_record(
    record_id: str, data: dict[str, Any]
) -> PlanRecord:
    """Désérialise un ``PlanRecord``.

    Args:
        record_id: ID source, utilisé uniquement pour le message
            d'erreur (D41).
        data: Le dict produit par :func:`serialize_plan_record`.

    Raises:
        PlanRecordError: si les données sont corrompues (JSON
            invalide, ``PlanError`` sous-jacent, champs manquants ou
            mal typés). L'appelant décide skip vs fail (D41).
    """
    try:
        plan = plan_from_dict(data["plan"])
        files_raw = data.get("files_touched", [])
        if not isinstance(files_raw, list):
            raise PlanRecordError(
                "files_touched must be a list, "
                f"got {type(files_raw).__name__}"
            )
        return PlanRecord(
            objective=data["objective"],
            plan=plan,
            files_touched=tuple(files_raw),
            outcome=data["outcome"],
            project_fingerprint=data["project_fingerprint"],
            timestamp=data["timestamp"],
            failure_reason=data.get("failure_reason", ""),
        )
    except PlanRecordError:
        raise
    except PlanError as exc:
        raise PlanRecordError(
            f"corrupted plan in record {record_id!r}: {exc}"
        ) from exc
    except Exception as exc:
        raise PlanRecordError(
            f"corrupted plan record {record_id!r}: {exc}"
        ) from exc


__all__ = [
    "Outcome",
    "PlanRecord",
    "PlanRecordError",
    "deserialize_plan_record",
    "now_utc_iso",
    "serialize_plan_record",
]
