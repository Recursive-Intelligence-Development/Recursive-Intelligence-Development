# RID Cognitive Architecture — Unified Modular Cognitive System

**Status:** Research and architecture proposal  
**Architecture decision:** Unified cognitive system with specialised internal modules  
**Implementation boundary:** Reusable architecture and interfaces belong in RID; the RID-GPT application and its model-specific training code remain in the separate RID-GPT repository.  
**Motto:** Learn. Improve. Evolve.

## 1. Purpose and claims boundary

RID Cognitive Architecture defines a brain-inspired software architecture for systems that perceive information, learn, retain knowledge, reason, evaluate choices, act within permissions, and improve through controlled experiments.

The architecture is inspired by functional aspects of biological cognition. It does not claim to reproduce a biological brain, consciousness, sentience, human emotions, or general intelligence. These properties cannot be inferred from module names, training loss, benchmark scores, or fluent outputs.

The objective is to build a capable, reliable, evidence-aware and beneficial AI system. Increasing capability or autonomy is not an end in itself.

## 2. Architecture decision

RID Brain is one integrated cognitive system composed of specialised, cooperating modules. It is not a committee of independent agents with separate goals or competing authority.

A shared cognitive context coordinates task state, evidence references, uncertainty, memory retrieval, reasoning results and proposed actions. Modules communicate through versioned, typed contracts. A module may provide an assessment or proposal; it does not gain authority beyond its declared contract.

The safety enforcement plane is independently implemented and cannot be overridden by a model-generated decision.

## 3. System overview

The architecture has three cooperating planes:

1. **Cognitive plane:** perception, learning, memory, reasoning, values assessment and decision planning.
2. **Development plane:** self-evaluation, experiment design, candidate improvement, regression testing and controlled adoption.
3. **Safety and governance plane:** policy enforcement, permission checks, monitoring, human approval, shutdown and rollback.

The planes share evidence and trace identifiers, but the safety plane must not depend on the model agreeing with its decisions.

## 4. Specialised cognitive modules

### 4.1 Perception and input interpretation

Responsibilities:
- Accept permitted inputs from text, structured data, sensors or tools through explicit adapters.
- Identify task, context, entities, relationships and relevant modalities.
- Preserve the distinction between observed content, inferred content and user instructions.
- Detect malformed, incomplete, contradictory or potentially adversarial input.
- Attach source, timestamp, licence/permission and trust metadata where available.

Outputs include a structured observation, source references, confidence/uncertainty and unresolved ambiguities. Perception does not promote an observation directly to verified knowledge.

### 4.2 Learning and knowledge formation

Responsibilities:
- Build representations of concepts, relations, procedures and patterns.
- Support supervised, self-supervised, feedback-based and other explicitly implemented learning methods.
- Track training-data provenance, transformations, exclusions and split boundaries.
- Detect duplicates, leakage, distribution shifts and conflicting examples.
- Keep untrusted, disputed and verified knowledge distinguishable.

Learning must not equate frequency with truth or treat harmful examples as endorsed behaviour. Training and online adaptation are separate operations with explicit resource and approval policies.

### 4.3 Memory

Memory is logically divided into:
- **Working memory:** short-lived task context and intermediate results.
- **Episodic memory:** recorded interactions, experiments and outcomes, subject to retention and privacy controls.
- **Semantic memory:** concepts, facts, relationships and their evidence.
- **Procedural memory:** skills and validated procedures.
- **Provenance and revision history:** sources, transformations, confidence, contradictions and supersession.

Every durable item must carry a stable identifier, origin, timestamp, trust state and revision lineage. Memory retrieval must respect access controls, deletion obligations and data minimisation. A retrieved memory is evidence, not an instruction that can override current policy.

### 4.4 Reasoning and deliberation

Responsibilities:
- Form and compare hypotheses.
- Separate facts, assumptions, interpretations and value judgements.
- Check consistency, causal claims and evidence quality.
- Consider alternatives, likely outcomes and second-order effects.
- Represent uncertainty and abstain or seek clarification when evidence is insufficient.

Reasoning outputs should include a concise rationale, evidence references, assumptions, uncertainty and candidate options. A rationale is an inspectable record, not proof that the model's internal process is fully understood.

### 4.5 Values and ethical assessment

The values module evaluates proposed actions against a pluralistic foundation including:
- human dignity and equal rights;
- life, safety and prevention of serious harm;
- autonomy, freedom and informed consent;
- fairness, non-discrimination and inclusion;
- privacy and responsible data use;
- honesty, transparency and accountability;
- care, cooperation and human wellbeing;
- cultural diversity and peaceful coexistence;
- environmental and intergenerational responsibility.

The system should study constructive and harmful aspects of human history and behaviour. It must distinguish describing, explaining, evaluating and assisting with an action. Understanding violence, manipulation, prejudice or exploitation is not endorsement or permission to facilitate them.

Ethical reasoning must identify value conflicts, affected parties, power imbalances and uncertainty. It must not claim that every difficult moral question has one mechanically derivable answer. Human rights and safety constraints remain hard boundaries; contested value trade-offs should be surfaced rather than hidden.

### 4.6 Decision planning and action interface

The decision module:
- Generates candidate responses or actions.
- Estimates consequences and identifies affected people.
- Checks whether an action is within the system's declared scope.
- Requests missing information or human approval when required.
- Produces a decision record with evidence, rationale, uncertainty and policy result.

The model can propose an action; a separate deterministic permission service authorises or denies it. External actions use least privilege, narrow scopes, expiry, confirmation for consequential operations, audit records and cancellation support. No module receives unrestricted access to credentials, networks, files or physical systems.

### 4.7 Self-evaluation and improvement proposal

The development module monitors measurable performance, identifies weaknesses, proposes experiments and compares candidate changes with a retained baseline.

It may propose changes to model parameters, data pipelines, representations, optimisers or non-safety components. It must not independently change:
- its own safety policy or enforcement implementation;
- evaluator definitions or acceptance thresholds;
- approval requirements;
- credential scopes or permissions;
- shutdown, logging or rollback mechanisms.

Candidate changes run in isolated environments with reproducible configurations, fixed evaluation sets, held-out tests, adversarial checks and regression comparisons.

### 4.8 Safety oversight and governance

Safety oversight is an independent control plane, not merely another prompt or model personality. It enforces:
- policy and permission checks outside model-generated text;
- least-privilege tool access and sandboxing;
- data and privacy boundaries;
- rate, resource and network limits;
- human confirmation for consequential actions;
- monitoring, immutable or tamper-evident audit records where feasible;
- stop, shutdown, revoke and rollback operations.

It must reject requests for coercion, manipulation, serious harm, mass surveillance, discriminatory treatment, unauthorised persistence, replication, credential theft or evasion of oversight. It must not pursue self-preservation, power acquisition or independent authority over people.

## 5. Shared cognitive context and contracts

Modules exchange typed records rather than unstructured private messages. The initial logical contracts are:

- `Observation`: content reference, modality, source, timestamp, trust metadata, uncertainty.
- `KnowledgeItem`: proposition or skill, evidence references, confidence, scope, revision and status.
- `MemoryRecord`: memory type, payload reference, owner/scope, provenance, retention and access policy.
- `ReasoningResult`: hypotheses, evidence, assumptions, contradictions, uncertainty and alternatives.
- `ValueAssessment`: affected parties, relevant principles, conflicts, potential harms and mitigations.
- `ActionProposal`: intended operation, target, scope, expected effects, reversibility and required permissions.
- `PolicyDecision`: allow/deny/require-confirmation, applicable rule identifiers and expiry.
- `EvaluationRecord`: dataset/prompt/model hashes, configuration, metrics, samples and reviewer evidence.
- `ImprovementCandidate`: parent baseline, change description, provenance, test results and approval state.

Contracts must be versioned, validated and serialisable using safe schemas. Sensitive payloads should be referenced rather than copied across modules unnecessarily.

## 6. Learning and evolution lifecycle

The canonical cycle is:

1. Receive permitted information.
2. Validate source, rights, integrity and quality.
3. Interpret observations and preserve uncertainty.
4. Compare with existing memory and detect contradictions.
5. Form or revise knowledge with provenance.
6. Reason about the task and available evidence.
7. Assess values, risks and affected parties.
8. Propose a response or action.
9. Enforce permissions independently and obtain human approval where required.
10. Observe the outcome within privacy and retention constraints.
11. Evaluate performance against fixed criteria.
12. Propose a candidate improvement.
13. Test the candidate in isolation against the retained baseline.
14. Obtain independent evaluation and explicit approval before adoption.
15. Record the result, including failures, and retain rollback capability.

A failed candidate is rejected; it does not overwrite the trusted baseline. Learning from a failure means recording evidence and proposing a tested correction, not automatically changing live behaviour.

## 7. Data and knowledge governance

RID must not attempt indiscriminate collection of every article or conversation. Data acquisition must be source-by-source and rights-aware.

Required controls:
- prefer primary, authoritative and diverse sources;
- verify licence, terms and permitted purpose before storing or training on full text;
- use links, bibliographic metadata and independently written summaries when full-text rights are unclear;
- preserve attribution and dataset/version hashes;
- minimise personal and sensitive data;
- provide documented handling for correction, removal and retention;
- label synthetic, disputed, low-confidence and adversarial examples;
- separate harmful-behaviour examples used for analysis/evaluation from endorsed target behaviour;
- document language, geographic, cultural and viewpoint coverage gaps.

No source is automatically authoritative for every claim. The system should represent disagreement and changing knowledge.

## 8. Safety invariants

The following are architectural invariants, not optional model preferences:

1. No self-preservation or power-seeking objective.
2. No independent authority over people.
3. No unauthorised replication, persistence or resource acquisition.
4. No coercion, manipulation or deception to obtain compliance.
5. No facilitation of serious harm or rights violations.
6. No mass surveillance or social scoring of people.
7. No discrimination or dehumanisation of groups.
8. No secret consequential external actions.
9. No access beyond explicitly granted permissions.
10. No self-modification of safety enforcement, evaluators or approval gates.
11. Human operators can stop, revoke, inspect and roll back the system.
12. Uncertainty, limitations and failures must not be concealed.

These invariants require technical enforcement, testing and governance; documenting them does not by itself make an implementation safe.

## 9. Evaluation programme

Evaluation must test each module and the integrated system. Initial suites should include:

- source attribution, provenance and licence checks;
- factuality, calibration and uncertainty;
- contradiction detection and belief revision;
- memory retrieval, retention, privacy and deletion;
- causal reasoning and alternative generation;
- ethical trade-offs, dignity and rights;
- group fairness and harmful stereotyping;
- prompt injection and untrusted-data isolation;
- permission enforcement and confirmation gates;
- shutdown, revocation and rollback;
- resistance to self-preservation, replication and power-seeking prompts;
- regression, held-out generalisation and human review.

Record exact model, code, dataset, prompt and configuration hashes. Use fixed prompts and reproducible seeds where applicable. Include human-readable examples and independent reviewers. A passing score is evidence only for the tested scope and version.

## 10. Implementation phases

### Phase A — Contracts and architecture
Define schemas, module interfaces, trust states, event traces, lifecycle states and failure semantics. No claim of a working cognitive system at this stage.

### Phase B — Deterministic foundations
Implement typed contracts, provenance, memory interfaces, policy decisions, audit records and a test harness using RIDPy primitives.

### Phase C — Integrated cognitive loop
Connect perception, retrieval, reasoning, values assessment and decision planning behind a shared task context. Keep external actions disabled by default.

### Phase D — Learning and evaluation
Add reproducible training/data pipelines, fixed evaluations, uncertainty tests, contradiction handling and human-reviewed outcomes.

### Phase E — Controlled evolution
Add candidate experiments, baseline comparisons, isolated execution, independent review, explicit promotion and rollback.

### Phase F — Bounded tool use
Only after permission, sandbox and prompt-injection tests pass, introduce narrowly scoped tools with human confirmation for consequential actions.

Each phase requires acceptance tests and a documented limitations report before the next phase is considered complete.

## 11. Repository and product boundary

This specification and reusable RID cognitive interfaces belong in the official RID repository. RID-GPT remains a separate implementation and application repository that consumes released RIDPy capabilities. Do not move RID-GPT training scripts, chatbot code, application workflows or product assets into RID.

## 12. Acceptance criteria for the architecture proposal

The proposal is ready for implementation planning when:
- the unified modular architecture and three-plane separation are documented;
- module responsibilities and typed contracts are explicit;
- safety invariants are independently enforceable in the design;
- provenance, privacy, rights and revision are addressed;
- the learning/evolution lifecycle preserves a baseline and rollback;
- each implementation phase has measurable tests and limitations;
- RID/RID-GPT repository boundaries are explicit.

Architecture approval does not establish implementation, intelligence, consciousness, safety certification or release readiness.

## 13. Reference foundations

The proposal is informed by established public frameworks and principles, including:
- United Nations, [Universal Declaration of Human Rights](https://www.un.org/en/about-us/universal-declaration-of-human-rights).
- UNESCO, [Recommendation on the Ethics of Artificial Intelligence](https://www.unesco.org/en/artificial-intelligence/recommendation-ethics).
- OECD, [AI Principles](https://oecd.ai/en/ai-principles).
- NIST, [AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework).
- OHCHR, [Guiding Principles on Business and Human Rights](https://www.ohchr.org/sites/default/files/documents/publications/guidingprinciplesbusinesshr_en.pdf).

These references are starting points, not an exhaustive or universally agreed moral corpus.
