"""Shared task context and append-only event trace for cognitive modules."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
from typing import Any
import hashlib
import json

from ._validation import json_snapshot, non_empty_text
from .contracts import ModuleId


@dataclass(frozen=True, slots=True)
class ContextEvent:
    sequence: int
    event_id: str
    module: ModuleId
    event_type: str
    payload: dict[str, Any]
    created_at: str
    previous_hash: str | None
    event_hash: str


class CognitiveContext:
    """Thread-safe in-memory coordination context; not durable or access isolation."""

    def __init__(self, task_id: str, *, metadata: dict[str, Any] | None = None):
        self.task_id = non_empty_text(task_id, "task_id")
        self._metadata = json_snapshot(metadata or {}, "metadata")
        self._events: list[ContextEvent] = []
        self._lock = RLock()

    @property
    def metadata(self) -> dict[str, Any]:
        with self._lock:
            return json_snapshot(self._metadata, "metadata")

    @property
    def events(self) -> tuple[ContextEvent, ...]:
        with self._lock:
            return tuple(self._copy_event(event) for event in self._events)

    def append(self, module: ModuleId, event_type: str,
               payload: dict[str, Any]) -> ContextEvent:
        if not isinstance(module, ModuleId):
            raise TypeError("module must be a ModuleId")
        event_type = non_empty_text(event_type, "event_type", maximum=128)
        snapshot = json_snapshot(payload, "payload")
        with self._lock:
            sequence = len(self._events) + 1
            previous_hash = self._events[-1].event_hash if self._events else None
            created_at = datetime.now(timezone.utc).isoformat()
            event_id = f"{self.task_id}:{sequence}"
            body = {
                "task_id": self.task_id, "sequence": sequence, "event_id": event_id,
                "module": module.value, "event_type": event_type, "payload": snapshot,
                "created_at": created_at, "previous_hash": previous_hash,
            }
            encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            digest = hashlib.sha256(encoded).hexdigest()
            event = ContextEvent(sequence, event_id, module, event_type, snapshot,
                                 created_at, previous_hash, digest)
            self._events.append(event)
            return self._copy_event(event)

    @staticmethod
    def _copy_event(event: ContextEvent) -> ContextEvent:
        # Frozen dataclasses do not freeze nested dictionaries; never expose the
        # internally hash-verified payload object to callers.
        return ContextEvent(
            event.sequence, event.event_id, event.module, event.event_type,
            json_snapshot(event.payload, "payload"), event.created_at,
            event.previous_hash, event.event_hash,
        )

    def verify_chain(self) -> bool:
        with self._lock:
            previous = None
            for event in self._events:
                body = {
                    "task_id": self.task_id, "sequence": event.sequence,
                    "event_id": event.event_id, "module": event.module.value,
                    "event_type": event.event_type, "payload": event.payload,
                    "created_at": event.created_at, "previous_hash": previous,
                }
                encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
                if event.previous_hash != previous or hashlib.sha256(encoded).hexdigest() != event.event_hash:
                    return False
                previous = event.event_hash
            return True
