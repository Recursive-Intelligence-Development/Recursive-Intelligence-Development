"""Durable, scoped, append-only and versioned cognitive memory."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
import hashlib
import json
from typing import Any

from .contracts import MemoryRecord
from .provenance import ProvenanceRecord, TrustLevel
from .storage import JsonPayloadCodec, PayloadCodec, SQLiteCognitiveDatabase


class MemoryIntegrityError(RuntimeError):
    """Raised when a stored memory revision fails its integrity checks."""


class MemoryClassification(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    SENSITIVE = "sensitive"


_CLASSIFICATION_RANK = {
    MemoryClassification.PUBLIC: 0,
    MemoryClassification.INTERNAL: 1,
    MemoryClassification.CONFIDENTIAL: 2,
    MemoryClassification.SENSITIVE: 3,
}


@dataclass(frozen=True, slots=True)
class MemorySnapshot:
    record: MemoryRecord | None
    revision: int
    created_at: str
    classification: MemoryClassification
    payload_sha256: str
    expires_at: str | None = None
    deleted: bool = False


def _timestamp(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def _provenance_to_json(records: tuple[ProvenanceRecord, ...]) -> list[dict[str, Any]]:
    return [
        {
            "source": item.source, "source_type": item.source_type,
            "observed_at": item.observed_at, "recorded_at": item.recorded_at,
            "content_sha256": item.content_sha256, "licence": item.licence,
            "transformation": item.transformation, "trust": item.trust.value,
        }
        for item in records
    ]


def _provenance_from_json(values: list[dict[str, Any]]) -> tuple[ProvenanceRecord, ...]:
    records = []
    for item in values:
        data = dict(item)
        data["trust"] = TrustLevel(data["trust"])
        records.append(ProvenanceRecord(**data))
    return tuple(records)


class SQLiteMemoryStore:
    """Versioned memory with mandatory exact-scope access and integrity checks.

    CONFIDENTIAL and SENSITIVE payloads are rejected unless the configured
    codec explicitly advertises encryption. Use an authenticated-encryption
    codec supplied by the host; the built-in codec is plaintext only.
    """

    def __init__(
        self,
        database: SQLiteCognitiveDatabase,
        *,
        codec: PayloadCodec | None = None,
    ):
        self.database = database
        self.codec = codec or JsonPayloadCodec()

    @staticmethod
    def _associated_data(scope: str, memory_id: str, revision: int, schema: int) -> bytes:
        return f"rid-memory|{scope}|{memory_id}|{revision}|{schema}".encode("utf-8")

    def _encode(self, value: dict[str, Any], *, aad: bytes, classification: MemoryClassification) -> bytes:
        if classification in {MemoryClassification.CONFIDENTIAL, MemoryClassification.SENSITIVE}:
            if not self.codec.is_encrypted:
                raise PermissionError(
                    "confidential/sensitive memory requires a host-supplied authenticated-encryption codec"
                )
        payload = self.codec.encode(value, associated_data=aad)
        if not isinstance(payload, bytes) or not payload:
            raise TypeError("payload codec must return non-empty bytes")
        return payload

    def _decode(self, payload: bytes, *, aad: bytes, expected_digest: str) -> dict[str, Any]:
        digest = hashlib.sha256(payload).hexdigest()
        if digest != expected_digest:
            raise MemoryIntegrityError("stored memory payload digest mismatch")
        try:
            value = self.codec.decode(payload, associated_data=aad)
        except Exception as exc:
            raise MemoryIntegrityError("stored memory payload could not be authenticated or decoded") from exc
        if not isinstance(value, dict):
            raise MemoryIntegrityError("decoded memory payload is not an object")
        return value

    def _append(
        self,
        connection,
        *,
        owner_scope: str,
        memory_id: str,
        memory_type: str,
        retention_policy: str,
        classification: MemoryClassification,
        body: dict[str, Any],
        schema_version: int,
        expires_at: str | None,
        deleted: bool,
    ) -> MemorySnapshot:
        row = connection.execute(
            "SELECT COALESCE(MAX(revision), 0) AS revision FROM memory_versions "
            "WHERE owner_scope = ? AND memory_id = ?",
            (owner_scope, memory_id),
        ).fetchone()
        revision = int(row["revision"]) + 1
        created_at = datetime.now(timezone.utc).isoformat()
        aad = self._associated_data(owner_scope, memory_id, revision, schema_version)
        payload = self._encode(body, aad=aad, classification=classification)
        digest = hashlib.sha256(payload).hexdigest()
        connection.execute(
            """INSERT INTO memory_versions
               (owner_scope, memory_id, revision, schema_version, memory_type,
                retention_policy, classification, payload, payload_sha256,
                created_at, expires_at, deleted)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (owner_scope, memory_id, revision, schema_version, memory_type,
             retention_policy, classification.value, payload, digest,
             created_at, expires_at, int(deleted)),
        )
        record = None
        if not deleted:
            record = MemoryRecord(
                memory_id, memory_type, body["payload"], _provenance_from_json(body["provenance"]),
                owner_scope, retention_policy, schema_version,
            )
        return MemorySnapshot(record, revision, created_at, classification, digest, expires_at, deleted)

    def put(
        self,
        record: MemoryRecord,
        *,
        classification: MemoryClassification = MemoryClassification.INTERNAL,
        expires_at: str | None = None,
    ) -> MemorySnapshot:
        if not isinstance(record, MemoryRecord):
            raise TypeError("record must be a MemoryRecord")
        if not isinstance(classification, MemoryClassification):
            raise TypeError("classification must be a MemoryClassification")
        if expires_at is not None:
            expires_at = _timestamp(expires_at, "expires_at")
        body = {
            "payload": record.payload,
            "provenance": _provenance_to_json(record.provenance),
        }
        with self.database.transaction() as connection:
            previous = connection.execute(
                """SELECT classification FROM memory_versions
                   WHERE owner_scope = ? AND memory_id = ?
                   ORDER BY revision DESC LIMIT 1""",
                (record.owner_scope, record.memory_id),
            ).fetchone()
            if previous is not None:
                previous_classification = MemoryClassification(previous["classification"])
                if _CLASSIFICATION_RANK[classification] < _CLASSIFICATION_RANK[previous_classification]:
                    raise PermissionError("memory revisions cannot downgrade privacy classification")
            return self._append(
                connection, owner_scope=record.owner_scope, memory_id=record.memory_id,
                memory_type=record.memory_type, retention_policy=record.retention_policy,
                classification=classification, body=body, schema_version=record.schema_version,
                expires_at=expires_at, deleted=False,
            )

    def _from_row(self, row) -> MemorySnapshot:
        classification = MemoryClassification(row["classification"])
        aad = self._associated_data(
            row["owner_scope"], row["memory_id"], int(row["revision"]), int(row["schema_version"]),
        )
        body = self._decode(row["payload"], aad=aad, expected_digest=row["payload_sha256"])
        record = None
        if not row["deleted"]:
            try:
                record = MemoryRecord(
                    row["memory_id"], row["memory_type"], body["payload"],
                    _provenance_from_json(body["provenance"]), row["owner_scope"],
                    row["retention_policy"], int(row["schema_version"]),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise MemoryIntegrityError("stored memory record failed schema validation") from exc
        return MemorySnapshot(
            record, int(row["revision"]), row["created_at"], classification,
            row["payload_sha256"], row["expires_at"], bool(row["deleted"]),
        )

    def get(
        self,
        owner_scope: str,
        memory_id: str,
        *,
        revision: int | None = None,
        include_deleted: bool = False,
    ) -> MemorySnapshot | None:
        if not owner_scope or not isinstance(owner_scope, str):
            raise ValueError("an exact owner_scope is required")
        if not memory_id or not isinstance(memory_id, str):
            raise ValueError("memory_id is required")
        with self.database.read() as connection:
            if revision is None:
                row = connection.execute(
                    """SELECT * FROM memory_versions
                       WHERE owner_scope = ? AND memory_id = ?
                       ORDER BY revision DESC LIMIT 1""",
                    (owner_scope, memory_id),
                ).fetchone()
            else:
                row = connection.execute(
                    """SELECT * FROM memory_versions
                       WHERE owner_scope = ? AND memory_id = ? AND revision = ?""",
                    (owner_scope, memory_id, revision),
                ).fetchone()
        if row is None:
            return None
        snapshot = self._from_row(row)
        if snapshot.deleted and not include_deleted:
            return None
        if snapshot.expires_at and not snapshot.deleted:
            if datetime.fromisoformat(snapshot.expires_at) <= datetime.now(timezone.utc):
                return None
        return snapshot

    def history(self, owner_scope: str, memory_id: str) -> tuple[MemorySnapshot, ...]:
        if not owner_scope or not memory_id:
            raise ValueError("exact owner_scope and memory_id are required")
        with self.database.read() as connection:
            rows = connection.execute(
                """SELECT * FROM memory_versions
                   WHERE owner_scope = ? AND memory_id = ? ORDER BY revision""",
                (owner_scope, memory_id),
            ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    def list(self, owner_scope: str, *, limit: int = 100) -> tuple[MemorySnapshot, ...]:
        if not owner_scope:
            raise ValueError("an exact owner_scope is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer from 1 to 1000")
        with self.database.read() as connection:
            rows = connection.execute(
                """SELECT v.* FROM memory_versions AS v
                   JOIN (
                     SELECT memory_id, MAX(revision) AS revision
                     FROM memory_versions WHERE owner_scope = ? GROUP BY memory_id
                   ) AS latest
                   ON v.memory_id = latest.memory_id AND v.revision = latest.revision
                      AND v.owner_scope = ?
                   WHERE v.deleted = 0
                   ORDER BY v.created_at DESC LIMIT ?""",
                (owner_scope, owner_scope, limit),
            ).fetchall()
        results = []
        for row in rows:
            snapshot = self._from_row(row)
            if snapshot.expires_at and datetime.fromisoformat(snapshot.expires_at) <= datetime.now(timezone.utc):
                continue
            results.append(snapshot)
        return tuple(results)

    def delete(self, owner_scope: str, memory_id: str) -> MemorySnapshot:
        current = self.get(owner_scope, memory_id, include_deleted=True)
        if current is None:
            raise KeyError(memory_id)
        if current.deleted or current.record is None:
            raise KeyError(f"memory {memory_id!r} is already deleted")
        with self.database.transaction() as connection:
            return self._append(
                connection, owner_scope=owner_scope, memory_id=memory_id,
                memory_type=current.record.memory_type,
                retention_policy=current.record.retention_policy,
                classification=current.classification, body={"payload": {}, "provenance": []},
                schema_version=current.record.schema_version, expires_at=None, deleted=True,
            )

    def verify_integrity(self) -> tuple[str, ...]:
        issues = []
        database_results = self.database.integrity_check()
        if database_results != ("ok",):
            issues.append("sqlite_integrity:" + ";".join(database_results))
        with self.database.read() as connection:
            rows = connection.execute("SELECT * FROM memory_versions ORDER BY owner_scope, memory_id, revision").fetchall()
        for row in rows:
            try:
                self._from_row(row)
            except Exception as exc:
                issues.append(f"{row['owner_scope']}:{row['memory_id']}:{row['revision']}:{type(exc).__name__}")
        return tuple(issues)

    def purge(self, owner_scope: str, memory_id: str) -> int:
        """Permanently remove all local revisions for one exact owner and ID.

        This cannot erase external backups, snapshots or caller-exported copies.
        Encrypted deployments must also apply their key-destruction policy.
        """
        if not owner_scope or not memory_id:
            raise ValueError("exact owner_scope and memory_id are required")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM memory_versions WHERE owner_scope = ? AND memory_id = ?",
                (owner_scope, memory_id),
            )
            removed = int(cursor.rowcount)
        with self.database.read() as connection:
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            connection.execute("VACUUM")
        return removed

    def backup_to(self, destination: str | Path) -> Path:
        return self.database.backup_to(destination)
