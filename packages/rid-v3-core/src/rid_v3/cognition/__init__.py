"""Phase A contracts for RID's unified modular cognitive system.

This package provides typed coordination primitives only. It does not implement
learning, reasoning, autonomous action, or a safety certification.
"""
from .context import CognitiveContext, ContextEvent
from .contracts import (
    ActionProposal, EvaluationRecord, KnowledgeItem, MemoryRecord, ModuleId,
    Observation, PolicyDecision, ReasoningResult, ValueAssessment,
)
from .lifecycle import LifecycleState, LifecycleStateMachine
from .provenance import ProvenanceRecord, TrustLevel

__all__ = (
    "ActionProposal", "CognitiveContext", "ContextEvent", "EvaluationRecord",
    "KnowledgeItem", "LifecycleState", "LifecycleStateMachine", "MemoryRecord",
    "ModuleId", "Observation", "PolicyDecision", "ProvenanceRecord",
    "ReasoningResult", "TrustLevel", "ValueAssessment",
)
