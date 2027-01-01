# RID Cognitive Architecture — Phase B Implementation

**Status:** Implemented in RID; RIDPy publication is a separate approval and has not occurred.  
**Package surface:** `rid.cognition` in RIDPy.  
**Repository boundary:** reusable cognitive infrastructure is in RID; RID-GPT remains a separate consumer.

## Delivered capabilities

### 1. Durable, versioned memory

`SQLiteCognitiveDatabase` provides a schema-versioned SQLite foundation. `SQLiteMemoryStore` appends a new revision for each write, retains prior revisions, records provenance and retention metadata, supports exact owner-scope reads, tombstones, history, integrity verification and online SQLite backups.

Every revision stores a SHA-256 digest of its serialized payload. A write cannot lower an existing record's privacy classification; callers must purge and recreate a record to reduce its classification. This detects accidental corruption and payload edits that do not also update the digest. It is **not** an authenticated append-only ledger: a database owner or attacker able to rewrite the database and digests can rewrite history.

### 2. Knowledge storage and retrieval

`SQLiteKnowledgeStore` stores versioned, evidence-bearing claims and retrieves them through bounded keyword matching. Revision and retraction preserve the original privacy classification; knowledge purge removes all local revisions for the exact scope and ID. Results preserve confidence, provenance, status, revision number and content digest. Search is lexical; this implementation does not include embeddings, semantic search or an LLM-based fact checker.

### 3. Contradiction detection and revision

The first deterministic contradiction rule compares normalized subject/relation pairs. Different object values or opposite polarity are reported as conflicts. The incoming claim and the conflicting latest revisions are marked `disputed`; no claim is silently selected as true. `revise` appends a replacement revision and retains previous revisions. `resolve_conflict` records an explicit reviewer decision, activates the selected claim and marks direct competing claims rejected without deleting their history. A model score never resolves a conflict automatically.

This is a structural contradiction detector, not a general natural-language entailment engine. It can miss paraphrases, temporal changes, different scopes and conflicts requiring domain knowledge.

### 4. Perception and learning integration

`PerceptionModule` and `LearningModule` protocols define narrow typed interfaces. `PerceptionLearningPipeline` validates the observation, persists an episodic memory record, passes the observation and shared context to the learner, then writes evidence-linked claims to the knowledge store. It rejects a learner output that drops the originating observation's provenance. Context events contain IDs and trust metadata rather than copying the raw input.

A memory write is durable even if a later learning call fails. The pipeline is not one cross-database transaction and does not train or update model weights itself.

### 5. Independent policy enforcement

`SafetyPolicyEngine` evaluates host-issued capability grants bound to exact owner scope, operation, target, scope and expiry. Unknown operations are denied. Protected safety-control and self-persistence operations are hard-denied even when a grant is present. A grant's `approved_by` field records who authorised the capability; it does **not** consent to every later action.

For proposals requiring confirmation, the host must supply a separate `HumanApproval` receipt bound to the exact proposal ID and owner scope, with an approver and expiry. The host must create this receipt only after authenticating the person and obtaining explicit consent. `GuardedExecutor` consumes each approval ID once, preventing replay through that executor.

`GuardedExecutor` checks policy immediately before dispatch and invokes only a handler registered by the host. It records the policy result through an optional audit callback and never calls the handler for deny/confirmation outcomes. Model-generated text, a `PolicyDecision` record, or a broad capability grant is not itself action-specific consent.

This is a **same-process application-level gate, not an OS sandbox**. It cannot stop malicious Python code that already has direct access to a handler, credentials, files or network APIs. Keep grants, handlers and this executor in a trusted host process; expose only narrow request interfaces to model code. Use OS/container isolation and network/credential controls for hostile-code boundaries.

## Privacy, integrity and recovery

- Every memory/knowledge operation requires an exact owner scope; no wildcard or cross-scope listing API is provided.
- The SQLite database file and online backup are created with owner-only filesystem permissions where the platform supports POSIX modes. This is defence in depth, not an account boundary. The built-in `JsonPayloadCodec` is plaintext. Confidential and sensitive writes fail closed unless a host-supplied codec declares encryption. Production deployments must supply an audited authenticated-encryption adapter (for example, an AEAD construction), manage keys outside the repository, bind the supplied associated data, and define rotation and key-destruction procedures. The boolean codec contract is an integration boundary, not cryptographic verification.
- Provenance and claim text are included in the encoded payload. Owner scope, record IDs, revisions, classification labels, timestamps and digests remain visible to SQLite.
- `delete` appends a tombstone and retains revision history. `purge` removes every local revision for one exact memory ID/scope and checkpoints/compacts the local database. The `retention_policy` label is metadata, not a scheduler; expiry is enforced on reads only, and hosts must implement scheduled purge. Knowledge records provide equivalent `retract` and `purge` operations. It cannot erase backups, external exports, filesystem snapshots or copies already retrieved by a caller. Encrypted deployments should use cryptographic erasure/key rotation where appropriate and separately expire backups.
- `backup_to` uses SQLite's online backup API. Verify the restored copy before use. Backups contain the same data and must receive the same encryption, access, retention and deletion protections as the source.
- SHA-256 checks detect payload corruption but do not authenticate an untrusted database administrator. SQLite integrity checks and content digests are not proof against a malicious party able to rewrite both data and digests.

## Minimal usage

```python
from rid.cognition import (
    MemoryRecord, MemoryClassification, ProvenanceRecord, TrustLevel,
    SQLiteCognitiveDatabase, SQLiteMemoryStore,
)

db = SQLiteCognitiveDatabase("rid-memory.sqlite")
memory = SQLiteMemoryStore(db)  # plaintext codec: non-confidential data only
source = ProvenanceRecord(
    "operator-input", "user", "2027-01-01T00:00:00+00:00",
    "2027-01-01T00:00:00+00:00", trust=TrustLevel.UNASSESSED,
)
record = MemoryRecord(
    "episode-1", "episodic", {"summary": "an observed event"},
    (source,), "account:123", "application_managed",
)
saved = memory.put(record, classification=MemoryClassification.INTERNAL)
restored = memory.get("account:123", "episode-1")
assert restored.revision == saved.revision
```

Do not use a real account identifier in public examples or logs. The example scope is illustrative.

## Qualification

The Phase B test module covers durable reopen, append-only revisions, scope isolation, tombstones and purge, confidential-write denial without encryption, payload tampering, backup recovery, knowledge search/revision/contradictions, perception-to-learning integration, default-deny and hard-deny policy behavior, exact capability matching, expiry, proposal-bound human approvals, approval replay rejection and guarded dispatch.

A passing test suite establishes only the tested behavior for this code revision. It does not certify the model, the encryption adapter, host deployment, database filesystem permissions, legal compliance or the system as safe in general.
