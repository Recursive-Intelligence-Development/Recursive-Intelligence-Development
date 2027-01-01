"""SQLite persistence primitives and payload-codec contracts for RID cognition.

The default JSON codec is intentionally plaintext and is only suitable for
non-confidential data. Hosts must inject an authenticated-encryption codec for
confidential or sensitive records. The codec is responsible for key custody,
nonce management, authentication, rotation and recovery.
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import json
import os
import sqlite3
from threading import RLock
from typing import Any, Mapping, Protocol, runtime_checkable


@runtime_checkable
class PayloadCodec(Protocol):
    """Host-supplied serializer/encryption adapter bound to associated data."""

    @property
    def is_encrypted(self) -> bool: ...

    def encode(self, value: Mapping[str, Any], *, associated_data: bytes) -> bytes: ...

    def decode(self, payload: bytes, *, associated_data: bytes) -> dict[str, Any]: ...


class JsonPayloadCodec:
    """Canonical JSON serialization with no encryption or confidentiality."""

    is_encrypted = False

    def encode(self, value: Mapping[str, Any], *, associated_data: bytes) -> bytes:
        del associated_data
        try:
            return json.dumps(
                dict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("payload must be finite JSON-compatible data") from exc

    def decode(self, payload: bytes, *, associated_data: bytes) -> dict[str, Any]:
        del associated_data
        try:
            value = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("stored payload is not valid UTF-8 JSON") from exc
        if not isinstance(value, dict):
            raise ValueError("stored payload must decode to a JSON object")
        return value


class CognitiveDatabaseError(RuntimeError):
    """Raised when the durable cognitive database cannot be used safely."""


class SQLiteCognitiveDatabase:
    """Thread-safe, schema-versioned SQLite database shared by cognitive stores.

    A single connection is serialized by an RLock. SQLite transactions are
    committed atomically. The database is not an access-control boundary; every
    store API still requires an exact owner scope.
    """

    SCHEMA_VERSION = 1

    def __init__(self, path: str | Path, *, timeout: float = 10.0):
        if str(path) == ":memory:":
            self.path = ":memory:"
        else:
            resolved = Path(path).expanduser().resolve()
            resolved.parent.mkdir(parents=True, exist_ok=True)
            self.path = str(resolved)
            descriptor = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
            os.close(descriptor)
            os.chmod(self.path, 0o600)
        self._lock = RLock()
        self._closed = False
        self._connection = sqlite3.connect(
            self.path, timeout=timeout, isolation_level=None, check_same_thread=False,
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA busy_timeout = 10000")
        self._connection.execute("PRAGMA secure_delete = ON")
        if self.path != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
            self._connection.execute("PRAGMA synchronous = FULL")
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        with self._lock:
            version = int(self._connection.execute("PRAGMA user_version").fetchone()[0])
            if version not in (0, self.SCHEMA_VERSION):
                raise CognitiveDatabaseError(
                    f"unsupported cognitive database schema {version}; "
                    f"this version supports {self.SCHEMA_VERSION}"
                )
            if version == self.SCHEMA_VERSION:
                return
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS memory_versions (
                    owner_scope TEXT NOT NULL,
                    memory_id TEXT NOT NULL,
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    schema_version INTEGER NOT NULL,
                    memory_type TEXT NOT NULL,
                    retention_policy TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    payload BLOB NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    deleted INTEGER NOT NULL DEFAULT 0 CHECK(deleted IN (0, 1)),
                    PRIMARY KEY (owner_scope, memory_id, revision)
                );
                CREATE INDEX IF NOT EXISTS memory_scope_created
                    ON memory_versions(owner_scope, created_at);

                CREATE TABLE IF NOT EXISTS knowledge_versions (
                    owner_scope TEXT NOT NULL,
                    knowledge_id TEXT NOT NULL,
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    schema_version INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    payload BLOB NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    revision_reason TEXT NOT NULL,
                    supersedes_revision INTEGER,
                    deleted INTEGER NOT NULL DEFAULT 0 CHECK(deleted IN (0, 1)),
                    PRIMARY KEY (owner_scope, knowledge_id, revision)
                );
                CREATE INDEX IF NOT EXISTS knowledge_scope_status
                    ON knowledge_versions(owner_scope, status);
                """
            )
            self._connection.execute(f"PRAGMA user_version = {self.SCHEMA_VERSION}")

    @contextmanager
    def transaction(self):
        """Yield the connection inside one serialized write transaction."""
        with self._lock:
            if self._closed:
                raise CognitiveDatabaseError("cognitive database is closed")
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                yield self._connection
            except BaseException:
                self._connection.rollback()
                raise
            else:
                self._connection.commit()

    @contextmanager
    def read(self):
        """Yield the connection while preventing concurrent use of this handle."""
        with self._lock:
            if self._closed:
                raise CognitiveDatabaseError("cognitive database is closed")
            yield self._connection

    def integrity_check(self) -> tuple[str, ...]:
        with self.read() as connection:
            return tuple(row[0] for row in connection.execute("PRAGMA integrity_check"))

    def backup_to(self, destination: str | Path) -> Path:
        """Create a consistent SQLite backup using SQLite's online backup API."""
        target_path = Path(destination).expanduser().resolve()
        source_path = Path(self.path).expanduser().resolve() if self.path != ":memory:" else None
        if source_path is not None and source_path == target_path:
            raise ValueError("backup destination must differ from the source database")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(target_path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(descriptor)
        os.chmod(target_path, 0o600)
        with self.read() as source:
            target = sqlite3.connect(str(target_path))
            try:
                source.backup(target)
                check = target.execute("PRAGMA integrity_check").fetchone()[0]
                if check != "ok":
                    raise CognitiveDatabaseError(f"backup integrity check failed: {check}")
            finally:
                target.close()
        return target_path

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._connection.close()
                self._closed = True

    def __enter__(self) -> "SQLiteCognitiveDatabase":
        if self._closed:
            raise CognitiveDatabaseError("cognitive database is closed")
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
