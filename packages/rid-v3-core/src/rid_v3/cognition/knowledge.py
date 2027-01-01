"""Evidence-bearing knowledge storage, retrieval and conservative contradiction handling."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
import hashlib
import re
from typing import Any

from .memory import (
    MemoryClassification, _CLASSIFICATION_RANK, _provenance_from_json, _provenance_to_json,
)
from .provenance import ProvenanceRecord, TrustLevel
from .storage import JsonPayloadCodec, PayloadCodec, SQLiteCognitiveDatabase


class KnowledgeIntegrityError(RuntimeError):
    """Raised when a stored knowledge revision fails its integrity checks."""


@dataclass(frozen=True, slots=True)
class KnowledgeClaim:
    knowledge_id: str
    subject: str
    relation: str
    object_value: str
    polarity: bool
    provenance: tuple[ProvenanceRecord, ...]
    confidence: float = 0.5
    schema_version: int = 1

    def __post_init__(self):
        for name in ("knowledge_id", "subject", "relation", "object_value"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 4096:
                raise ValueError(f"{name} must be non-empty text up to 4096 characters")
            object.__setattr__(self, name, value.strip())
        if not isinstance(self.polarity, bool):
            raise TypeError("polarity must be a boolean")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if not self.provenance or any(not isinstance(item, ProvenanceRecord) for item in self.provenance):
            raise ValueError("provenance must contain at least one ProvenanceRecord")
        if self.schema_version != 1:
            raise ValueError("only knowledge schema_version=1 is currently supported")


@dataclass(frozen=True, slots=True)
class KnowledgeRevision:
    claim: KnowledgeClaim
    revision: int
    status: str
    created_at: str
    payload_sha256: str
    classification: MemoryClassification
    revision_reason: str = ""
    supersedes_revision: int | None = None


@dataclass(frozen=True, slots=True)
class KnowledgeConflict:
    owner_scope: str
    existing_knowledge_id: str
    incoming_knowledge_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class KnowledgeWriteResult:
    revision: KnowledgeRevision
    conflicts: tuple[KnowledgeConflict, ...]


def _normal(value: str) -> str:
    return " ".join(value.casefold().split())


def _claim_body(claim: KnowledgeClaim) -> dict[str, Any]:
    return {
        "subject": claim.subject,
        "relation": claim.relation,
        "object_value": claim.object_value,
        "polarity": claim.polarity,
        "confidence": float(claim.confidence),
        "provenance": _provenance_to_json(claim.provenance),
    }


def _claim_from_body(knowledge_id: str, schema_version: int, body: dict[str, Any]) -> KnowledgeClaim:
    try:
        provenance = _provenance_from_json(body["provenance"])
        return KnowledgeClaim(
            knowledge_id, body["subject"], body["relation"], body["object_value"],
            body["polarity"], provenance, float(body["confidence"]), schema_version,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise KnowledgeIntegrityError("stored knowledge failed schema validation") from exc


class SQLiteKnowledgeStore:
    """Versioned SQLite knowledge store scoped to an exact owner namespace.

    Contradiction detection is deterministic and structural: claims conflict
    when normalized subject and relation match but object or polarity differs.
    It is not semantic reasoning and never decides which claim is true.
    """

    ACTIVE_STATUSES = frozenset({"provisional", "active", "disputed"})

    def __init__(
        self,
        database: SQLiteCognitiveDatabase,
        *,
        codec: PayloadCodec | None = None,
    ):
        self.database = database
        self.codec = codec or JsonPayloadCodec()

    @staticmethod
    def _aad(scope: str, knowledge_id: str, revision: int, schema_version: int) -> bytes:
        return f"rid-knowledge|{scope}|{knowledge_id}|{revision}|{schema_version}".encode("utf-8")

    def _encode(self, body: dict[str, Any], *, aad: bytes, classification: MemoryClassification) -> bytes:
        if classification in {MemoryClassification.CONFIDENTIAL, MemoryClassification.SENSITIVE} and not self.codec.is_encrypted:
            raise PermissionError("confidential/sensitive knowledge requires an authenticated-encryption codec")
        payload = self.codec.encode(body, associated_data=aad)
        if not isinstance(payload, bytes) or not payload:
            raise TypeError("payload codec must return non-empty bytes")
        return payload

    def _decode(self, row) -> dict[str, Any]:
        payload = row["payload"]
        if hashlib.sha256(payload).hexdigest() != row["payload_sha256"]:
            raise KnowledgeIntegrityError("stored knowledge payload digest mismatch")
        aad = self._aad(
            row["owner_scope"], row["knowledge_id"], int(row["revision"]), int(row["schema_version"]),
        )
        try:
            value = self.codec.decode(payload, associated_data=aad)
        except Exception as exc:
            raise KnowledgeIntegrityError("stored knowledge could not be authenticated or decoded") from exc
        if not isinstance(value, dict):
            raise KnowledgeIntegrityError("stored knowledge payload is not an object")
        return value

    def _from_row(self, row) -> KnowledgeRevision:
        claim = _claim_from_body(row["knowledge_id"], int(row["schema_version"]), self._decode(row))
        return KnowledgeRevision(
            claim, int(row["revision"]), row["status"], row["created_at"],
            row["payload_sha256"], MemoryClassification(row["classification"]),
            row["revision_reason"], row["supersedes_revision"],
        )

    def _latest_rows(self, connection, owner_scope: str):
        return connection.execute(
            """SELECT v.* FROM knowledge_versions AS v
               JOIN (
                 SELECT knowledge_id, MAX(revision) AS revision
                 FROM knowledge_versions WHERE owner_scope = ? GROUP BY knowledge_id
               ) AS latest
               ON v.owner_scope = ? AND v.knowledge_id = latest.knowledge_id
                  AND v.revision = latest.revision
               WHERE v.deleted = 0""",
            (owner_scope, owner_scope),
        ).fetchall()

    def _append(
        self,
        connection,
        *,
        owner_scope: str,
        claim: KnowledgeClaim,
        status: str,
        classification: MemoryClassification,
        reason: str,
        supersedes_revision: int | None,
    ) -> KnowledgeRevision:
        latest = connection.execute(
            """SELECT COALESCE(MAX(revision), 0) AS revision FROM knowledge_versions
               WHERE owner_scope = ? AND knowledge_id = ?""",
            (owner_scope, claim.knowledge_id),
        ).fetchone()
        revision = int(latest["revision"]) + 1
        aad = self._aad(owner_scope, claim.knowledge_id, revision, claim.schema_version)
        payload = self._encode(_claim_body(claim), aad=aad, classification=classification)
        digest = hashlib.sha256(payload).hexdigest()
        created_at = datetime.now(timezone.utc).isoformat()
        connection.execute(
            """INSERT INTO knowledge_versions
               (owner_scope, knowledge_id, revision, schema_version, status,
                classification, payload, payload_sha256, created_at, revision_reason,
                supersedes_revision, deleted)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
            (owner_scope, claim.knowledge_id, revision, claim.schema_version, status,
             classification.value, payload, digest, created_at, reason, supersedes_revision),
        )
        return KnowledgeRevision(claim, revision, status, created_at, digest, classification, reason, supersedes_revision)

    @staticmethod
    def _conflict(left: KnowledgeClaim, right: KnowledgeClaim) -> bool:
        same_key = _normal(left.subject) == _normal(right.subject) and _normal(left.relation) == _normal(right.relation)
        incompatible = _normal(left.object_value) != _normal(right.object_value) or left.polarity != right.polarity
        return same_key and incompatible

    def add(
        self,
        owner_scope: str,
        claim: KnowledgeClaim,
        *,
        classification: MemoryClassification = MemoryClassification.INTERNAL,
        revision_reason: str = "new evidence",
    ) -> KnowledgeWriteResult:
        if not owner_scope or not isinstance(owner_scope, str):
            raise ValueError("an exact owner_scope is required")
        if not isinstance(claim, KnowledgeClaim):
            raise TypeError("claim must be a KnowledgeClaim")
        if not isinstance(classification, MemoryClassification):
            raise TypeError("classification must be a MemoryClassification")
        conflicts: list[KnowledgeConflict] = []
        with self.database.transaction() as connection:
            previous = connection.execute(
                """SELECT * FROM knowledge_versions WHERE owner_scope = ? AND knowledge_id = ?
                   ORDER BY revision DESC LIMIT 1""",
                (owner_scope, claim.knowledge_id),
            ).fetchone()
            previous_revision = int(previous["revision"]) if previous else None
            if previous is not None:
                previous_classification = MemoryClassification(previous["classification"])
                if _CLASSIFICATION_RANK[classification] < _CLASSIFICATION_RANK[previous_classification]:
                    raise PermissionError("knowledge revisions cannot downgrade privacy classification")
            active = self._latest_rows(connection, owner_scope)
            conflicting_rows = []
            for row in active:
                if row["knowledge_id"] == claim.knowledge_id or row["status"] in {"retracted", "rejected"}:
                    continue
                existing = self._from_row(row).claim
                if self._conflict(existing, claim):
                    conflicting_rows.append((row, existing))
                    conflicts.append(KnowledgeConflict(
                        owner_scope, existing.knowledge_id, claim.knowledge_id,
                        "same subject and relation have incompatible object values or polarity",
                    ))
            status = "disputed" if conflicts else "provisional"
            revision = self._append(
                connection, owner_scope=owner_scope, claim=claim, status=status,
                classification=classification, reason=revision_reason,
                supersedes_revision=previous_revision,
            )
            for row, existing in conflicting_rows:
                if row["status"] != "disputed":
                    self._append(
                        connection, owner_scope=owner_scope, claim=existing, status="disputed",
                        classification=MemoryClassification(row["classification"]),
                        reason=f"contradicted by {claim.knowledge_id}",
                        supersedes_revision=int(row["revision"]),
                    )
        return KnowledgeWriteResult(revision, tuple(conflicts))

    def revise(
        self,
        owner_scope: str,
        knowledge_id: str,
        replacement: KnowledgeClaim,
        *,
        reason: str,
        classification: MemoryClassification | None = None,
    ) -> KnowledgeWriteResult:
        if replacement.knowledge_id != knowledge_id:
            raise ValueError("replacement knowledge_id must match the item being revised")
        current = self.get(owner_scope, knowledge_id)
        if current is None:
            raise KeyError(knowledge_id)
        effective_classification = classification or current.classification
        return self.add(
            owner_scope, replacement, classification=effective_classification, revision_reason=reason,
        )

    def retract(self, owner_scope: str, knowledge_id: str, *, reason: str) -> KnowledgeRevision:
        current = self.get(owner_scope, knowledge_id)
        if current is None:
            raise KeyError(knowledge_id)
        with self.database.transaction() as connection:
            return self._append(
                connection, owner_scope=owner_scope, claim=current.claim, status="retracted",
                classification=current.classification, reason=reason,
                supersedes_revision=current.revision,
            )

    def _read_one(self, owner_scope: str, knowledge_id: str, revision: int | None = None):
        with self.database.read() as connection:
            if revision is None:
                row = connection.execute(
                    """SELECT * FROM knowledge_versions WHERE owner_scope = ? AND knowledge_id = ?
                       ORDER BY revision DESC LIMIT 1""",
                    (owner_scope, knowledge_id),
                ).fetchone()
            else:
                row = connection.execute(
                    """SELECT * FROM knowledge_versions
                       WHERE owner_scope = ? AND knowledge_id = ? AND revision = ?""",
                    (owner_scope, knowledge_id, revision),
                ).fetchone()
        return self._from_row(row) if row is not None else None

    def get(self, owner_scope: str, knowledge_id: str, *, revision: int | None = None) -> KnowledgeRevision | None:
        if not owner_scope or not knowledge_id:
            raise ValueError("exact owner_scope and knowledge_id are required")
        result = self._read_one(owner_scope, knowledge_id, revision)
        if result is None or result.status in {"retracted", "rejected"}:
            return None
        return result

    def history(self, owner_scope: str, knowledge_id: str) -> tuple[KnowledgeRevision, ...]:
        if not owner_scope or not knowledge_id:
            raise ValueError("exact owner_scope and knowledge_id are required")
        with self.database.read() as connection:
            rows = connection.execute(
                """SELECT * FROM knowledge_versions WHERE owner_scope = ? AND knowledge_id = ?
                   ORDER BY revision""",
                (owner_scope, knowledge_id),
            ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    def search(self, owner_scope: str, query: str, *, limit: int = 20) -> tuple[KnowledgeRevision, ...]:
        if not owner_scope or not isinstance(query, str) or not query.strip():
            raise ValueError("exact owner_scope and non-empty query are required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be an integer from 1 to 100")
        terms = tuple(dict.fromkeys(re.findall(r"[\w-]+", query.casefold())))
        if not terms:
            return ()
        with self.database.read() as connection:
            rows = self._latest_rows(connection, owner_scope)
        matches = []
        for row in rows:
            if row["status"] in {"retracted", "rejected"}:
                continue
            revision = self._from_row(row)
            haystack = " ".join((
                revision.claim.subject, revision.claim.relation, revision.claim.object_value,
            )).casefold()
            score = sum(1 for term in terms if term in haystack)
            if score:
                matches.append((score, revision))
        matches.sort(key=lambda item: (-item[0], item[1].claim.knowledge_id))
        return tuple(item[1] for item in matches[:limit])

    def find_contradictions(self, owner_scope: str) -> tuple[KnowledgeConflict, ...]:
        if not owner_scope:
            raise ValueError("an exact owner_scope is required")
        with self.database.read() as connection:
            rows = self._latest_rows(connection, owner_scope)
        claims = [
            self._from_row(row).claim for row in rows
            if row["status"] not in {"retracted", "rejected"}
        ]
        conflicts = []
        for index, left in enumerate(claims):
            for right in claims[index + 1:]:
                if self._conflict(left, right):
                    conflicts.append(KnowledgeConflict(
                        owner_scope, left.knowledge_id, right.knowledge_id,
                        "same subject and relation have incompatible object values or polarity",
                    ))
        return tuple(conflicts)

    def resolve_conflict(self, owner_scope: str, selected_knowledge_id: str, *,
                         reviewer: str, reason: str) -> KnowledgeRevision:
        """Record explicit human adjudication without deleting disputed history.

        The selected claim becomes active. Directly conflicting latest claims
        are marked rejected in new revisions. Nothing is auto-resolved by score.
        """
        if not owner_scope or not selected_knowledge_id:
            raise ValueError("exact owner_scope and selected_knowledge_id are required")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("reviewer must be non-empty text")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be non-empty text")
        with self.database.transaction() as connection:
            rows = self._latest_rows(connection, owner_scope)
            selected_row = next((row for row in rows if row["knowledge_id"] == selected_knowledge_id), None)
            if selected_row is None:
                raise KeyError(selected_knowledge_id)
            selected = self._from_row(selected_row)
            conflicting = []
            for row in rows:
                if row["knowledge_id"] == selected_knowledge_id or row["status"] in {"retracted", "rejected"}:
                    continue
                candidate = self._from_row(row)
                if self._conflict(selected.claim, candidate.claim):
                    conflicting.append(candidate)
            if not conflicting:
                raise ValueError("selected claim has no active structural contradiction to resolve")
            for candidate in conflicting:
                self._append(
                    connection, owner_scope=owner_scope, claim=candidate.claim, status="rejected",
                    classification=candidate.classification,
                    reason=f"rejected by {reviewer.strip()}: {reason.strip()}",
                    supersedes_revision=candidate.revision,
                )
            return self._append(
                connection, owner_scope=owner_scope, claim=selected.claim, status="active",
                classification=selected.classification,
                reason=f"selected by {reviewer.strip()}: {reason.strip()}",
                supersedes_revision=selected.revision,
            )

    def purge(self, owner_scope: str, knowledge_id: str) -> int:
        """Permanently remove all local revisions for one exact scope and ID.

        This does not erase backups or copies already exported by a caller.
        """
        if not owner_scope or not knowledge_id:
            raise ValueError("exact owner_scope and knowledge_id are required")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM knowledge_versions WHERE owner_scope = ? AND knowledge_id = ?",
                (owner_scope, knowledge_id),
            )
            removed = int(cursor.rowcount)
        with self.database.read() as connection:
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            connection.execute("VACUUM")
        return removed

    def verify_integrity(self) -> tuple[str, ...]:
        issues = []
        results = self.database.integrity_check()
        if results != ("ok",):
            issues.append("sqlite_integrity:" + ";".join(results))
        with self.database.read() as connection:
            rows = connection.execute(
                "SELECT * FROM knowledge_versions ORDER BY owner_scope, knowledge_id, revision"
            ).fetchall()
        for row in rows:
            try:
                self._from_row(row)
            except Exception as exc:
                issues.append(f"{row['owner_scope']}:{row['knowledge_id']}:{row['revision']}:{type(exc).__name__}")
        return tuple(issues)

    def backup_to(self, destination: str | Path) -> Path:
        return self.database.backup_to(destination)
