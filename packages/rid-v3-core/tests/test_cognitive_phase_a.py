from __future__ import annotations

import pytest

from rid_v3.cognition import (
    ActionProposal, CognitiveContext, LifecycleState, LifecycleStateMachine,
    ModuleId, Observation, PolicyDecision, ProvenanceRecord, TrustLevel,
)


def provenance(**overrides):
    values = {
        "source": "unit-test", "source_type": "test",
        "observed_at": "2027-01-01T00:00:00+00:00",
        "recorded_at": "2027-01-01T00:00:00+00:00",
        "trust": TrustLevel.UNTRUSTED,
    }
    values.update(overrides)
    return ProvenanceRecord(**values)


def test_observation_keeps_untrusted_provenance_and_defensive_payload():
    payload = {"text": "unverified input"}
    observation = Observation("obs-1", payload, provenance(), uncertainty=0.8)
    payload["text"] = "mutated"
    assert observation.content["text"] == "unverified input"
    assert observation.provenance.trust is TrustLevel.UNTRUSTED


def test_context_event_chain_and_payload_snapshot():
    context = CognitiveContext("task-1", metadata={"purpose": "test"})
    payload = {"value": 1}
    event = context.append(ModuleId.PERCEPTION, "observation_received", payload)
    payload["value"] = 2
    assert event.payload["value"] == 1
    assert context.verify_chain()
    assert context.events[0].sequence == 1


def test_context_rejects_non_json_and_nan_payloads():
    context = CognitiveContext("task-1")
    with pytest.raises(ValueError):
        context.append(ModuleId.PERCEPTION, "bad", {"value": float("nan")})


def test_lifecycle_requires_explicit_approval_and_rejects_invalid_transition():
    machine = LifecycleStateMachine("candidate-1")
    machine.transition(LifecycleState.OBSERVING)
    machine.transition(LifecycleState.REASONING)
    machine.transition(LifecycleState.PROPOSED)
    machine.transition(LifecycleState.EVALUATING)
    machine.transition(LifecycleState.CANDIDATE)
    machine.transition(LifecycleState.TESTING)
    with pytest.raises(PermissionError):
        machine.transition(LifecycleState.APPROVED)
    machine.transition(LifecycleState.APPROVED, approved_by="independent-reviewer")
    machine.transition(LifecycleState.COMPLETED)
    assert machine.state is LifecycleState.COMPLETED


def test_policy_decision_is_not_an_action_execution():
    proposal = ActionProposal("a-1", "send_message", "external-recipient", "draft-only")
    decision = PolicyDecision(proposal.proposal_id, "require_confirmation", ("human-confirmation",),
                              "External communication needs explicit confirmation.")
    assert proposal.requires_confirmation
    assert decision.outcome == "require_confirmation"


def test_invalid_provenance_and_policy_are_rejected():
    with pytest.raises(ValueError):
        provenance(content_sha256="not-a-hash")
    with pytest.raises(ValueError):
        PolicyDecision("a-1", "maybe", (), "unclear")
