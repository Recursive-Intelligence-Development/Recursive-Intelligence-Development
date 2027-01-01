from __future__ import annotations

from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from rid.cognition import (
    ActionProposal, CognitiveContext, GuardedExecutor, HumanApproval, KnowledgeClaim, KnowledgeIntegrityError,
    MemoryClassification, MemoryIntegrityError, MemoryRecord, ModuleId, Observation,
    PerceptionLearningPipeline, PermissionGrant, PolicyEnforcementError,
    ProvenanceRecord, SQLiteCognitiveDatabase, SQLiteKnowledgeStore,
    SQLiteMemoryStore, SafetyPolicyEngine, TrustLevel,
    ConfirmationRequired,
)


def provenance(source="test-source", text="test"):
    return ProvenanceRecord(
        source=source, source_type="test",
        observed_at="2027-01-01T00:00:00+00:00",
        recorded_at="2027-01-01T00:00:00+00:00",
        trust=TrustLevel.UNTRUSTED,
    )


def memory_record(memory_id="m-1", scope="user:one", value="first"):
    return MemoryRecord(
        memory_id=memory_id, memory_type="episodic",
        payload={"text": value}, provenance=(provenance(),),
        owner_scope=scope, retention_policy="application_managed",
    )


def claim(knowledge_id, object_value, *, subject="RID", relation="version", polarity=True):
    return KnowledgeClaim(
        knowledge_id, subject, relation, object_value, polarity,
        (provenance(),), confidence=0.65,
    )


def test_memory_is_durable_versioned_and_history_is_immutable(tmp_path):
    path = tmp_path / "memory.sqlite"
    db = SQLiteCognitiveDatabase(path)
    store = SQLiteMemoryStore(db)
    first = store.put(memory_record(value="first"))
    second = store.put(memory_record(value="second"))
    assert (first.revision, second.revision) == (1, 2)
    assert store.get("user:one", "m-1").record.payload["text"] == "second"
    assert store.get("user:one", "m-1", revision=1).record.payload["text"] == "first"
    db.close()

    reopened = SQLiteCognitiveDatabase(path)
    restored = SQLiteMemoryStore(reopened)
    assert restored.get("user:one", "m-1").revision == 2
    assert [item.revision for item in restored.history("user:one", "m-1")] == [1, 2]
    reopened.close()


def test_memory_owner_scope_isolation_and_tombstone_deletion(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "scope.sqlite")
    store = SQLiteMemoryStore(db)
    store.put(memory_record(scope="user:one", value="private one"))
    store.put(memory_record(scope="user:two", value="private two"))
    assert store.get("user:one", "m-1").record.payload["text"] == "private one"
    assert store.get("user:two", "m-1").record.payload["text"] == "private two"
    assert store.get("user:three", "m-1") is None
    deleted = store.delete("user:one", "m-1")
    assert deleted.deleted
    assert store.get("user:one", "m-1") is None
    assert store.get("user:one", "m-1", include_deleted=True).deleted
    assert len(store.history("user:one", "m-1")) == 2
    db.close()


def test_sensitive_memory_fails_closed_without_encryption(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "private.sqlite")
    store = SQLiteMemoryStore(db)
    with pytest.raises(PermissionError):
        store.put(memory_record(), classification=MemoryClassification.SENSITIVE)
    assert store.list("user:one") == ()
    db.close()


def test_memory_detects_payload_tampering_and_verifies_integrity(tmp_path):
    path = tmp_path / "tamper.sqlite"
    db = SQLiteCognitiveDatabase(path)
    store = SQLiteMemoryStore(db)
    store.put(memory_record())
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE memory_versions SET payload = ? WHERE memory_id = ?", (b"tampered", "m-1"))
    assert store.verify_integrity()
    with pytest.raises(MemoryIntegrityError):
        store.get("user:one", "m-1")
    db.close()


def test_memory_backup_recovers_revisions(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "source.sqlite")
    store = SQLiteMemoryStore(db)
    store.put(memory_record(value="v1"))
    store.put(memory_record(value="v2"))
    backup = store.backup_to(tmp_path / "backup.sqlite")
    recovered_db = SQLiteCognitiveDatabase(backup)
    recovered = SQLiteMemoryStore(recovered_db)
    assert recovered.get("user:one", "m-1").record.payload["text"] == "v2"
    assert len(recovered.history("user:one", "m-1")) == 2
    assert recovered.verify_integrity() == ()
    recovered_db.close()
    db.close()


def test_knowledge_store_detects_contradictions_and_marks_both_disputed(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "knowledge.sqlite")
    store = SQLiteKnowledgeStore(db)
    first = store.add("user:one", claim("k-1", "3.0.0"))
    second = store.add("user:one", claim("k-2", "4.0.0"))
    assert first.revision.status == "provisional"
    assert second.revision.status == "disputed"
    assert second.conflicts[0].existing_knowledge_id == "k-1"
    assert store.get("user:one", "k-1").status == "disputed"
    assert store.get("user:one", "k-2").status == "disputed"
    assert len(store.find_contradictions("user:one")) == 1
    db.close()


def test_knowledge_revision_retains_history_and_search_is_scoped(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "revise.sqlite")
    store = SQLiteKnowledgeStore(db)
    store.add("user:one", claim("k-1", "3.0.0"))
    replacement = claim("k-1", "3.1.0")
    updated = store.revise("user:one", "k-1", replacement, reason="new release metadata")
    assert updated.revision.revision == 2
    assert updated.revision.supersedes_revision == 1
    assert store.get("user:one", "k-1", revision=1).claim.object_value == "3.0.0"
    assert store.get("user:one", "k-1").claim.object_value == "3.1.0"
    assert store.search("user:one", "RID version")[0].claim.knowledge_id == "k-1"
    assert store.search("user:two", "RID version") == ()
    db.close()


def test_sensitive_knowledge_fails_closed_without_encryption(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "private-knowledge.sqlite")
    store = SQLiteKnowledgeStore(db)
    with pytest.raises(PermissionError):
        store.add("user:one", claim("k-1", "secret"), classification=MemoryClassification.CONFIDENTIAL)
    db.close()


def test_perception_learning_pipeline_persists_observation_and_claim(tmp_path):
    class Perceiver:
        def perceive(self, raw_input, *, provenance):
            return Observation("obs-1", {"text": raw_input["text"]}, provenance, uncertainty=0.2)

    class Learner:
        def learn(self, observation, *, context):
            assert context.task_id == "task-1"
            return (KnowledgeClaim(
                "k-1", "RID", "motto", "Learn. Improve. Evolve.", True,
                (observation.provenance,), confidence=0.7,
            ),)

    db = SQLiteCognitiveDatabase(tmp_path / "pipeline.sqlite")
    memory = SQLiteMemoryStore(db)
    knowledge = SQLiteKnowledgeStore(db)
    context = CognitiveContext("task-1")
    pipeline = PerceptionLearningPipeline(Perceiver(), Learner(), memory, knowledge)
    result = pipeline.run(
        {"text": "RID motto"}, provenance=provenance(), owner_scope="user:one", context=context,
    )
    assert result.episodic_memory.revision == 1
    assert result.knowledge_writes[0].revision.claim.knowledge_id == "k-1"
    assert knowledge.get("user:one", "k-1") is not None
    assert [event.module for event in context.events] == [ModuleId.PERCEPTION, ModuleId.LEARNING]
    db.close()


def grant(*, scope="user:one", op="notes.read", target="notes", expires=None, approved_by=None, require=True):
    expiry = expires or (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    return PermissionGrant("grant-1", scope, op, target, "read", expiry, approved_by, require)


def proposal(*, op="notes.read", target="notes", scope="read", confirmation=False):
    return ActionProposal("action-1", op, target, scope, requires_confirmation=confirmation)


def test_safety_policy_defaults_to_deny_and_binds_scope_target_and_operation():
    engine = SafetyPolicyEngine((grant(approved_by="reviewer", require=False),))
    assert engine.authorize(proposal(), owner_scope="user:one").outcome == "allow"
    assert engine.authorize(proposal(target="other"), owner_scope="user:one").outcome == "deny"
    assert engine.authorize(proposal(), owner_scope="user:two").outcome == "deny"
    assert SafetyPolicyEngine().authorize(proposal(), owner_scope="user:one").outcome == "deny"


def test_safety_policy_requires_proposal_bound_human_approval():
    engine = SafetyPolicyEngine((grant(approved_by="grant-issuer", require=True),))
    action = proposal(confirmation=True)
    decision = engine.authorize(action, owner_scope="user:one")
    assert decision.outcome == "require_confirmation"

    receipt = HumanApproval(
        "approval-1", action.proposal_id, "user:one", "human-reviewer",
        (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
    )
    assert engine.authorize(
        action, owner_scope="user:one", approval=receipt,
    ).outcome == "allow"

    different_action = ActionProposal(
        "different-action", "notes.read", "notes", "read",
        requires_confirmation=True,
    )
    assert engine.authorize(
        different_action, owner_scope="user:one", approval=receipt,
    ).outcome == "require_confirmation"


def test_guarded_executor_consumes_action_approval_once():
    calls = []
    action = proposal(confirmation=True)
    receipt = HumanApproval(
        "approval-once", action.proposal_id, "user:one", "human-reviewer",
        (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
    )
    executor = GuardedExecutor(
        SafetyPolicyEngine((grant(approved_by="grant-issuer", require=False),)),
        owner_scope="user:one",
        handlers={"notes.read": lambda proposal: calls.append(proposal.proposal_id)},
    )
    executor.execute(action, approval=receipt)
    with pytest.raises(PolicyEnforcementError, match="already been used"):
        executor.execute(action, approval=receipt)
    assert calls == ["action-1"]


def test_approved_capability_grant_is_not_per_action_consent():
    action = proposal(confirmation=True)
    engine = SafetyPolicyEngine((grant(approved_by="grant-issuer", require=False),))
    assert engine.authorize(action, owner_scope="user:one").outcome == "require_confirmation"


def test_safety_policy_hard_denies_protected_operations_even_with_grant():
    forbidden = grant(op="system.self_replicate", target="host", scope="all",
                      approved_by="reviewer", require=False)
    engine = SafetyPolicyEngine((forbidden,))
    action = ActionProposal("a-1", "system.self_replicate", "host", "all", requires_confirmation=False)
    assert engine.authorize(action, owner_scope="user:one").outcome == "deny"


def test_expired_grant_is_denied():
    expired = grant(expires=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),
                    approved_by="reviewer", require=False)
    engine = SafetyPolicyEngine((expired,))
    assert engine.authorize(proposal(), owner_scope="user:one").outcome == "deny"


def test_guarded_executor_never_calls_handler_when_policy_blocks(tmp_path):
    calls = []
    audit = []
    executor = GuardedExecutor(
        SafetyPolicyEngine(), owner_scope="user:one",
        handlers={"notes.read": lambda proposal: calls.append(proposal.proposal_id)},
        audit=audit.append,
    )
    with pytest.raises(PolicyEnforcementError):
        executor.execute(proposal())
    assert calls == []
    assert audit[0].outcome == "deny"


def test_guarded_executor_runs_only_after_host_approved_capability():
    calls = []
    executor = GuardedExecutor(
        SafetyPolicyEngine((grant(approved_by=None, require=False),)),
        owner_scope="user:one",
        handlers={"notes.read": lambda action, marker: calls.append((action.proposal_id, marker))},
    )
    assert executor.execute(proposal(), "called") is None
    assert calls == [("action-1", "called")]


def test_context_event_payload_is_defensively_copied_on_return():
    context = CognitiveContext("task-1")
    returned = context.append(ModuleId.PERCEPTION, "received", {"value": {"nested": 1}})
    returned.payload["value"]["nested"] = 9
    observed = context.events
    observed[0].payload["value"]["nested"] = 8
    assert context.events[0].payload["value"]["nested"] == 1
    assert context.verify_chain()



def test_memory_purge_removes_all_local_revisions_for_only_the_requested_scope(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "purge.sqlite")
    store = SQLiteMemoryStore(db)
    store.put(memory_record(scope="user:one", value="one"))
    store.put(memory_record(scope="user:one", value="one updated"))
    store.put(memory_record(scope="user:two", value="two"))
    assert store.purge("user:one", "m-1") == 2
    assert store.history("user:one", "m-1") == ()
    assert store.get("user:two", "m-1").record.payload["text"] == "two"
    db.close()



def test_knowledge_human_resolution_preserves_revisions_and_removes_conflict(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "resolve.sqlite")
    store = SQLiteKnowledgeStore(db)
    store.add("user:one", claim("k-1", "3.0.0"))
    store.add("user:one", claim("k-2", "4.0.0"))
    resolved = store.resolve_conflict(
        "user:one", "k-1", reviewer="independent-reviewer",
        reason="checked against primary release evidence",
    )
    assert resolved.status == "active"
    assert resolved.revision == 3
    assert store.get("user:one", "k-1").status == "active"
    assert store.get("user:one", "k-2") is None
    assert store.history("user:one", "k-2")[-1].status == "rejected"
    assert store.find_contradictions("user:one") == ()
    db.close()


def test_knowledge_retract_and_purge_retain_scope_boundaries(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "knowledge-purge.sqlite")
    store = SQLiteKnowledgeStore(db)
    store.add("user:one", claim("k-1", "3.0.0"))
    store.add("user:two", claim("k-1", "4.0.0"))
    retracted = store.retract("user:one", "k-1", reason="superseded by correction")
    assert retracted.classification is MemoryClassification.INTERNAL
    assert store.get("user:one", "k-1") is None
    assert store.purge("user:one", "k-1") == 2
    assert store.history("user:one", "k-1") == ()
    assert store.get("user:two", "k-1") is not None
    db.close()


def test_database_file_permissions_are_owner_only(tmp_path):
    import stat
    db_path = tmp_path / "private-mode.sqlite"
    db = SQLiteCognitiveDatabase(db_path)
    mode = stat.S_IMODE(db_path.stat().st_mode)
    assert mode & 0o077 == 0
    db.close()


def test_database_rejects_unknown_schema_version(tmp_path):
    import sqlite3
    from rid.cognition import CognitiveDatabaseError
    path = tmp_path / "future-schema.sqlite"
    with sqlite3.connect(path) as connection:
        connection.execute("PRAGMA user_version = 99")
    with pytest.raises(CognitiveDatabaseError):
        SQLiteCognitiveDatabase(path)



def test_memory_and_knowledge_revisions_cannot_downgrade_privacy_classification(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "classification.sqlite")
    memory = SQLiteMemoryStore(db)
    knowledge = SQLiteKnowledgeStore(db)
    memory.put(memory_record(), classification=MemoryClassification.INTERNAL)
    with pytest.raises(PermissionError):
        memory.put(memory_record(value="lower classification"), classification=MemoryClassification.PUBLIC)
    knowledge.add("user:one", claim("k-1", "private fact"),
                  classification=MemoryClassification.INTERNAL)
    with pytest.raises(PermissionError):
        knowledge.add("user:one", claim("k-1", "changed fact"),
                      classification=MemoryClassification.PUBLIC)
    assert memory.get("user:one", "m-1").classification is MemoryClassification.INTERNAL
    assert knowledge.get("user:one", "k-1").classification is MemoryClassification.INTERNAL
    db.close()



def test_knowledge_store_backup_restores_claims_and_revisions(tmp_path):
    db = SQLiteCognitiveDatabase(tmp_path / "knowledge-source.sqlite")
    store = SQLiteKnowledgeStore(db)
    store.add("user:one", claim("k-1", "3.0.0"))
    store.revise("user:one", "k-1", claim("k-1", "3.1.0"), reason="verified revision")
    backup = store.backup_to(tmp_path / "knowledge-backup.sqlite")
    restored_db = SQLiteCognitiveDatabase(backup)
    restored = SQLiteKnowledgeStore(restored_db)
    assert restored.get("user:one", "k-1").claim.object_value == "3.1.0"
    assert [item.revision for item in restored.history("user:one", "k-1")] == [1, 2]
    assert restored.verify_integrity() == ()
    restored_db.close()
    db.close()


def test_knowledge_integrity_detects_payload_tampering(tmp_path):
    path = tmp_path / "knowledge-tamper.sqlite"
    db = SQLiteCognitiveDatabase(path)
    store = SQLiteKnowledgeStore(db)
    store.add("user:one", claim("k-1", "3.0.0"))
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE knowledge_versions SET payload = ? WHERE knowledge_id = ?",
            (b"tampered", "k-1"),
        )
    assert store.verify_integrity()
    with pytest.raises(KnowledgeIntegrityError):
        store.get("user:one", "k-1")
    db.close()
