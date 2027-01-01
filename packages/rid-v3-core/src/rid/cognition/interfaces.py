"""Typed adapters connecting perception, learning, episodic memory and knowledge."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Protocol

from .context import CognitiveContext
from .contracts import MemoryRecord, ModuleId, Observation
from .knowledge import KnowledgeClaim, KnowledgeWriteResult, SQLiteKnowledgeStore
from .memory import MemoryClassification, MemorySnapshot, SQLiteMemoryStore
from .provenance import ProvenanceRecord


class PerceptionModule(Protocol):
    """A perception adapter; observed content must retain its provenance."""

    def perceive(
        self,
        raw_input: Mapping[str, object],
        *,
        provenance: ProvenanceRecord,
    ) -> Observation: ...


class LearningModule(Protocol):
    """A learning adapter that proposes evidence-linked claims, not truths."""

    def learn(
        self,
        observation: Observation,
        *,
        context: CognitiveContext,
    ) -> Iterable[KnowledgeClaim]: ...


@dataclass(frozen=True, slots=True)
class PerceptionLearningResult:
    observation: Observation
    episodic_memory: MemorySnapshot
    knowledge_writes: tuple[KnowledgeWriteResult, ...]


class PerceptionLearningPipeline:
    """Connect perception to durable episodic memory and revision-aware knowledge.

    The pipeline preserves untrusted provenance and stores references/IDs in the
    shared trace rather than copying the observed text into the trace. A
    successful memory write is durable even if a later learner call fails.
    """

    def __init__(
        self,
        perception: PerceptionModule,
        learner: LearningModule,
        memory: SQLiteMemoryStore,
        knowledge: SQLiteKnowledgeStore,
    ):
        self.perception = perception
        self.learner = learner
        self.memory = memory
        self.knowledge = knowledge

    def run(
        self,
        raw_input: Mapping[str, object],
        *,
        provenance: ProvenanceRecord,
        owner_scope: str,
        context: CognitiveContext,
        memory_classification: MemoryClassification = MemoryClassification.INTERNAL,
        knowledge_classification: MemoryClassification = MemoryClassification.INTERNAL,
    ) -> PerceptionLearningResult:
        if not isinstance(raw_input, Mapping):
            raise TypeError("raw_input must be a mapping")
        if not owner_scope:
            raise ValueError("an exact owner_scope is required")
        if not isinstance(provenance, ProvenanceRecord):
            raise TypeError("provenance must be a ProvenanceRecord")
        if not isinstance(context, CognitiveContext):
            raise TypeError("context must be a CognitiveContext")

        observation = self.perception.perceive(raw_input, provenance=provenance)
        if not isinstance(observation, Observation):
            raise TypeError("perception module must return an Observation")
        if observation.provenance != provenance:
            raise ValueError("perception must preserve the supplied provenance record")

        memory_record = MemoryRecord(
            memory_id=f"observation:{observation.observation_id}",
            memory_type="episodic",
            payload=observation.content,
            provenance=(observation.provenance,),
            owner_scope=owner_scope,
            retention_policy="application_managed",
        )
        saved_memory = self.memory.put(memory_record, classification=memory_classification)
        context.append(
            ModuleId.PERCEPTION, "observation_persisted",
            {"observation_id": observation.observation_id, "memory_id": memory_record.memory_id,
             "trust": observation.provenance.trust.value},
        )

        proposed = self.learner.learn(observation, context=context)
        if proposed is None:
            raise TypeError("learning module must return an iterable of KnowledgeClaim records")
        claims = tuple(proposed)
        writes = []
        for claim in claims:
            if not isinstance(claim, KnowledgeClaim):
                raise TypeError("learning module outputs must be KnowledgeClaim records")
            if observation.provenance not in claim.provenance:
                raise ValueError("learned claims must retain the originating observation provenance")
            writes.append(self.knowledge.add(
                owner_scope, claim, classification=knowledge_classification,
                revision_reason=f"learned from observation {observation.observation_id}",
            ))
        context.append(
            ModuleId.LEARNING, "knowledge_candidates_recorded",
            {"observation_id": observation.observation_id,
             "knowledge_ids": [item.revision.claim.knowledge_id for item in writes],
             "disputed_count": sum(bool(item.conflicts) for item in writes)},
        )
        return PerceptionLearningResult(observation, saved_memory, tuple(writes))
