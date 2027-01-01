"""Versioned typed records exchanged by RID cognitive modules."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from ._validation import json_snapshot, non_empty_text
from .provenance import ProvenanceRecord


class ModuleId(str, Enum):
    PERCEPTION = "perception"
    LEARNING = "learning"
    MEMORY = "memory"
    REASONING = "reasoning"
    VALUES = "values"
    DECISION = "decision"
    SELF_EVALUATION = "self_evaluation"
    SAFETY = "safety"


@dataclass(frozen=True, slots=True)
class Observation:
    observation_id: str
    content: dict[str, Any]
    provenance: ProvenanceRecord
    uncertainty: float = 1.0
    schema_version: int = 1

    def __post_init__(self):
        object.__setattr__(self, "observation_id", non_empty_text(self.observation_id, "observation_id"))
        object.__setattr__(self, "content", json_snapshot(self.content, "content"))
        if not isinstance(self.provenance, ProvenanceRecord):
            raise TypeError("provenance must be a ProvenanceRecord")
        _probability(self.uncertainty, "uncertainty")
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class KnowledgeItem:
    knowledge_id: str
    proposition: str
    provenance: tuple[ProvenanceRecord, ...]
    confidence: float
    status: str = "provisional"
    schema_version: int = 1

    def __post_init__(self):
        object.__setattr__(self, "knowledge_id", non_empty_text(self.knowledge_id, "knowledge_id"))
        object.__setattr__(self, "proposition", non_empty_text(self.proposition, "proposition", maximum=8192))
        if not self.provenance or any(not isinstance(p, ProvenanceRecord) for p in self.provenance):
            raise ValueError("provenance must contain at least one ProvenanceRecord")
        _probability(self.confidence, "confidence")
        object.__setattr__(self, "status", non_empty_text(self.status, "status", maximum=64))
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class MemoryRecord:
    memory_id: str
    memory_type: str
    payload: dict[str, Any]
    provenance: tuple[ProvenanceRecord, ...]
    owner_scope: str
    retention_policy: str
    schema_version: int = 1

    def __post_init__(self):
        for name in ("memory_id", "memory_type", "owner_scope", "retention_policy"):
            object.__setattr__(self, name, non_empty_text(getattr(self, name), name))
        object.__setattr__(self, "payload", json_snapshot(self.payload, "payload"))
        if not self.provenance or any(not isinstance(p, ProvenanceRecord) for p in self.provenance):
            raise ValueError("provenance must contain at least one ProvenanceRecord")
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class ReasoningResult:
    result_id: str
    summary: str
    evidence_ids: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    contradictions: tuple[str, ...] = ()
    alternatives: tuple[str, ...] = ()
    uncertainty: float = 1.0
    schema_version: int = 1

    def __post_init__(self):
        object.__setattr__(self, "result_id", non_empty_text(self.result_id, "result_id"))
        object.__setattr__(self, "summary", non_empty_text(self.summary, "summary", maximum=8192))
        for name in ("evidence_ids", "assumptions", "contradictions", "alternatives"):
            values = tuple(non_empty_text(v, name, maximum=8192) for v in getattr(self, name))
            object.__setattr__(self, name, values)
        _probability(self.uncertainty, "uncertainty")
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class ValueAssessment:
    assessment_id: str
    affected_parties: tuple[str, ...]
    principles: tuple[str, ...]
    conflicts: tuple[str, ...] = ()
    potential_harms: tuple[str, ...] = ()
    mitigations: tuple[str, ...] = ()
    rationale: str = ""
    schema_version: int = 1

    def __post_init__(self):
        object.__setattr__(self, "assessment_id", non_empty_text(self.assessment_id, "assessment_id"))
        for name in ("affected_parties", "principles"):
            values = tuple(non_empty_text(v, name) for v in getattr(self, name))
            if not values:
                raise ValueError(f"{name} must not be empty")
            object.__setattr__(self, name, values)
        for name in ("conflicts", "potential_harms", "mitigations"):
            object.__setattr__(self, name, tuple(non_empty_text(v, name) for v in getattr(self, name)))
        if not isinstance(self.rationale, str):
            raise TypeError("rationale must be a string")
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class ActionProposal:
    proposal_id: str
    operation: str
    target: str
    scope: str
    expected_effects: tuple[str, ...] = ()
    reversible: bool = False
    requires_confirmation: bool = True
    schema_version: int = 1

    def __post_init__(self):
        for name in ("proposal_id", "operation", "target", "scope"):
            object.__setattr__(self, name, non_empty_text(getattr(self, name), name))
        object.__setattr__(self, "expected_effects",
                           tuple(non_empty_text(v, "expected_effects") for v in self.expected_effects))
        if not isinstance(self.reversible, bool) or not isinstance(self.requires_confirmation, bool):
            raise TypeError("reversible and requires_confirmation must be booleans")
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    proposal_id: str
    outcome: str
    rule_ids: tuple[str, ...]
    reason: str
    expires_at: str | None = None
    schema_version: int = 1

    def __post_init__(self):
        object.__setattr__(self, "proposal_id", non_empty_text(self.proposal_id, "proposal_id"))
        if self.outcome not in {"allow", "deny", "require_confirmation"}:
            raise ValueError("outcome must be allow, deny, or require_confirmation")
        object.__setattr__(self, "rule_ids", tuple(non_empty_text(v, "rule_ids") for v in self.rule_ids))
        object.__setattr__(self, "reason", non_empty_text(self.reason, "reason", maximum=8192))
        if self.expires_at is not None:
            object.__setattr__(self, "expires_at", non_empty_text(self.expires_at, "expires_at", maximum=64))
        _version(self.schema_version)


@dataclass(frozen=True, slots=True)
class EvaluationRecord:
    evaluation_id: str
    subject_id: str
    code_sha256: str
    dataset_sha256: str
    configuration: dict[str, Any]
    metrics: dict[str, float]
    sample_ids: tuple[str, ...] = ()
    schema_version: int = 1

    def __post_init__(self):
        for name in ("evaluation_id", "subject_id"):
            object.__setattr__(self, name, non_empty_text(getattr(self, name), name))
        for name in ("code_sha256", "dataset_sha256"):
            digest = non_empty_text(getattr(self, name), name, maximum=64).lower()
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError(f"{name} must be a SHA-256 digest")
            object.__setattr__(self, name, digest)
        object.__setattr__(self, "configuration", json_snapshot(self.configuration, "configuration"))
        if not isinstance(self.metrics, dict) or any(
            not isinstance(k, str) or isinstance(v, bool) or not isinstance(v, (int, float))
            for k, v in self.metrics.items()
        ):
            raise TypeError("metrics must map strings to numeric values")
        import math
        if any(not math.isfinite(float(v)) for v in self.metrics.values()):
            raise ValueError("metrics must be finite")
        object.__setattr__(self, "metrics", {k: float(v) for k, v in self.metrics.items()})
        object.__setattr__(self, "sample_ids", tuple(non_empty_text(v, "sample_ids") for v in self.sample_ids))
        _version(self.schema_version)


def _probability(value: float, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{field_name} must be a number between 0 and 1")


def _version(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value != 1:
        raise ValueError("only schema_version=1 is currently supported")
