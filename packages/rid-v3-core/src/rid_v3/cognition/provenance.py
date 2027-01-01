"""Provenance and trust metadata for cognitive observations and knowledge."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from ._validation import non_empty_text


class TrustLevel(str, Enum):
    UNASSESSED = "unassessed"
    UNTRUSTED = "untrusted"
    DISPUTED = "disputed"
    CORROBORATED = "corroborated"
    VERIFIED = "verified"


@dataclass(frozen=True, slots=True)
class ProvenanceRecord:
    source: str
    source_type: str
    observed_at: str
    recorded_at: str
    content_sha256: str | None = None
    licence: str | None = None
    transformation: str | None = None
    trust: TrustLevel = TrustLevel.UNASSESSED

    def __post_init__(self) -> None:
        object.__setattr__(self, "source", non_empty_text(self.source, "source"))
        object.__setattr__(self, "source_type", non_empty_text(self.source_type, "source_type", maximum=128))
        for name in ("observed_at", "recorded_at"):
            value = non_empty_text(getattr(self, name), name, maximum=64)
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
            if parsed.tzinfo is None:
                raise ValueError(f"{name} must include a timezone")
        if self.content_sha256 is not None:
            digest = non_empty_text(self.content_sha256, "content_sha256", maximum=64).lower()
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("content_sha256 must be a 64-character hexadecimal SHA-256 digest")
            object.__setattr__(self, "content_sha256", digest)
        if not isinstance(self.trust, TrustLevel):
            raise TypeError("trust must be a TrustLevel")
        for name in ("licence", "transformation"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, non_empty_text(value, name, maximum=2048))

    @classmethod
    def now(cls, *, source: str, source_type: str, content_sha256: str | None = None,
            licence: str | None = None, transformation: str | None = None,
            trust: TrustLevel = TrustLevel.UNASSESSED) -> "ProvenanceRecord":
        timestamp = datetime.now(timezone.utc).isoformat()
        return cls(source, source_type, timestamp, timestamp, content_sha256,
                   licence, transformation, trust)
