# IRRL-Ω — Independent Research Review Layer

## Purpose and integration boundary

IRRL-Ω is IMIA's independent inspection, reproduction, adversarial review, and reporting
contract layer. It is not a second proof registry or a mathematical truth oracle.

The canonical repositories already provide:
- `src/imia/proof_registry.py`: claims, assumptions, dependencies, formal checks, and theorem-claim traceability.
- `src/imia/campaign_evidence_registry.py`: typed campaign evidence and execution/reproduction records.
- `src/imia/research_workspace_registry.py`: an explicit evidence-to-claim bridge that preserves claim status.

IRRL reports must reference these existing identifiers and evidence records. An integration
adapter may append an evidence reference and provenance receipt to an existing claim while
preserving its status. IRRL must never create a parallel claim registry or promote a claim.

## Trust boundaries

| Record | Establishes | Does not establish |
|---|---|---|
| SHA-256 check | Supplied bytes match a declared digest | Source authenticity or author identity |
| Reviewer attestation | Expertise and conflict declaration were recorded | Verified credentials or absence of undisclosed conflicts |
| Rust validation | A record satisfies declared invariants | Correctness of its conclusions |
| Build replay | A pinned build was reproduced | Mathematical validity |
| Experiment replay | A specified experiment was reproduced | A universal theorem |
| Mathematical assessment | A reviewer recorded an assessment | Kernel-checked proof unless a separate formal artifact establishes it |
| Accepted review | Governance accepted a review record | Acceptance of the reviewed claim |

## Contract components

1. **Versioned dossier:** campaign ID, immutable revision, source commit, artifact roles,
   locators, SHA-256 digests, authorship metadata, and declared limitations.
2. **Reviewer attestation:** stable reviewer ID, expertise, explicit identity-assurance
   label, and conflict declaration. Self-attestation is never upgraded to verified identity.
3. **Assignment gate:** requires a conflict declaration, rejects declared conflicts, and
   prevents dossier authors from reviewing their own dossier.
4. **Lifecycle contract:** enforces invitation, registration, conflict check, assignment,
   evidence access, review, submission, independent audit, reproduction disposition,
   and governance review.
5. **Structured report:** findings reference dossier artifacts and bind to the exact revision.
6. **Reproduction record:** build and experiment outcomes are separate. Either reproduced
   execution requires environment, input, output digests, and an execution-log artifact.
7. **Governance boundary:** no IRRL state named PROVEN exists; reports do not transition claims.

## Artifact verification

`ResearchDossier::validate` checks dossier structure and digest syntax. It does not claim
that remote locator bytes have been retrieved. The caller must retrieve artifact bytes from
a trusted ingestion boundary and call `verify_artifact_payloads`, which requires exactly
one payload per declared artifact and recomputes every digest. This detects byte changes
relative to the dossier's declared hashes; it does not establish that the original hashes
or source were authentic.

The review-report digest is bound to caller-supplied canonical dossier bytes by
`validate_with_dossier_bytes`. Callers must use a deterministic serialization format.

## Review workstreams

- **Formalization:** theorem declaration, proposition scope, definitions, imports, axiom and
  dependency report, admitted placeholders, and unresolved obligations.
- **Mathematics:** quantifiers, domains, assumptions, inference steps, lemmas, edge cases,
  alternative formulations, and counterexamples.
- **Numerical methodology:** precision, truncation, conditioning, error bounds, zero-finding
  methodology, and finite-to-global inference boundaries.
- **Reproducibility:** pinned source revision, toolchain, dependencies, environment, inputs,
  parameters, random seeds where applicable, outputs, logs, and digests.
- **Adversarial review:** counterexamples, hidden assumptions, circular dependencies, scope
  drift, and failure modes. Negative findings are first-class outputs.

## Security and integrity limits

The Rust crate validates contracts and verifies caller-supplied bytes. It does not yet
provide signed reviewer credentials, trusted timestamping, durable append-only storage,
identity-provider integration, relationship-graph conflict detection, automated Lean
axiom extraction, or sandboxed remote execution. The current self-review check compares
reviewer IDs with dossier author IDs; it cannot discover undisclosed institutional,
financial, supervisory, or collaboration relationships.

Public pseudonyms may be used. Private contact information belongs in a separate
consent-controlled system. Hashes do not authenticate authorship or publisher identity.

## Outcome semantics

Keep three outcomes distinct:
- build: reproduced / not reproduced / inconclusive / not run;
- experiment: reproduced / not reproduced / inconclusive / not run;
- mathematical assessment: not assessed / review completed / objection raised / inconclusive.

A Lean build is not theorem review. Numerical replay is not proof of an unbounded claim.
An accepted review is not a TECT-X claim transition.

## Integration contract

An eventual adapter must:
1. Resolve the referenced campaign, claim, and evidence IDs against the existing IMIA registries.
2. Validate the review report and artifact provenance before linking.
3. Add only a review-evidence reference and provenance receipt.
4. Preserve claim status and all existing assumptions, dependencies, formal checks, and traceability.
5. Reject unknown claim/evidence IDs, duplicate evidence IDs, stale dossier revisions, and invalid report digests.
6. Leave any claim-state decision to TECT-X's separately authorized governance process.

The Rust crate supplies the typed review contracts and artifact checks. The Python
`IndependentReviewGateway` now provides an initial operational layer over the existing
`ProofRegistry` and `CampaignEvidenceRegistry`: invitations resolve existing claim/evidence
IDs; reviewer registration requires an explicit conflict declaration; assignment rejects
declared conflicts, author self-review, and mismatched expertise; submitted reports bind to
the exact dossier revision and digest; findings must cite invited evidence; and review
reports are linked as evidence while preserving the claim's existing status.

The gateway stores invitations, reviewer attestations, assignments, reports, and a
sequence-numbered SHA-256 hash-chain journal in SQLite. Event rows are protected against
ordinary update/delete operations, and `verify_event_chain` recomputes the journal chain.
This is local tamper-evidence, not a distributed trust anchor or a cryptographic signature.
The registry adapter mutates the in-memory registry objects; the caller must persist the
resulting registry snapshots. Multi-resource persistence is not a single atomic transaction.

Still out of scope: a public researcher portal, email delivery, verified institutional
identity, signed reviewer credentials, trusted timestamps, relationship-graph conflict
detection, Lean axiom extraction, and isolated replay execution. These require separate
security and infrastructure work; the gateway must not be represented as providing them.

## Riemann Hypothesis review boundary

The RH dossier must identify exact theorem declarations and their dependency closure,
including assumptions and admitted placeholders. Finite numerical diagnostics must remain
finite-scope evidence; they cannot establish or exclude the unrestricted Riemann Hypothesis.


## Initial gateway API

The current Python entry point is `imia.independent_review_gateway.IndependentReviewGateway`.
It accepts an existing `ProofRegistry` and `CampaignEvidenceRegistry` plus a SQLite path.

1. `create_invitation(...)` validates the claim and every evidence reference before storing a scoped invitation.
2. `register_reviewer(...)` records expertise, an explicit conflict declaration, and a labeled identity-assurance level.
3. `assign(...)` rejects conflicted reviewers, dossier authors, and expertise/scope mismatches.
4. `submit_report(...)` rejects stale dossier revisions, unassigned submitters, out-of-scope findings, and unsupported outcome vocabulary. It records build, experiment, and mathematical assessment separately.
5. `record_independent_audit(...)` requires a separate auditor and binds the audit to the submitted report digest.
6. `record_governance_decision(...)` requires a completed audit and records ACCEPTED_AS_REVIEW or REVISION_REQUESTED; it cannot promote the scientific claim.
7. `verify_event_chain()` verifies journal sequence integrity. `get_report(...)` verifies the stored report digest.

A successful report submission adds a typed review-evidence reference to the existing claim
and provenance, but leaves its status unchanged. The review is not automatically accepted
by governance, and the journal does not authenticate the reviewer or the original dossier.


## Durable report-evidence outbox

Report submission now inserts the report, its assignment-state transition, the
`REPORT_SUBMITTED` journal event, and a pending evidence-link operation in one
SQLite transaction. The outbox stores the target claim ID and the complete typed
evidence-record payload. A failed in-memory registry update therefore does not
erase the report or lose the work required to link it.

`reconcile_evidence_links(report_id=..., max_items=...)` processes pending
operations idempotently. It recognizes an already-registered matching evidence
record, adds the evidence/provenance reference only if absent, validates the
existing proof registry, and marks the operation complete with a journal event.
Failures retain the operation as PENDING with an incremented attempt count and
bounded error text. `evidence_outbox_status(report_id)` exposes retry metadata.

The outbox is durable within the SQLite database and survives gateway-object
recreation. Registry objects are still in-memory: deployments must persist their
registry snapshots and restore them before reconciliation. This is not a
distributed transaction or a guarantee against loss of unpersisted registry
snapshots. The local SQLite journal and outbox also require normal database
backup, access-control, and integrity protections.


## Startup recovery orchestration

`imia.irrl_startup_recovery.IRRLStartupRecovery` coordinates the startup sequence across the
persistent registry snapshot store and the gateway's durable evidence outbox. Construct it
with the same proof/evidence registry objects used by both adapters, then call
`recover()` before exposing the gateway to request handlers.

The recovery sequence is deliberately fail-closed:

1. Verify the complete registry snapshot digest/version chain and require at least one
   persisted snapshot.
2. Verify the gateway event-journal hash chain before changing live registry state.
3. Restore the latest fully validated proof/evidence snapshot in place.
4. Drain pending report-evidence outbox entries through the gateway's idempotent
   `reconcile_evidence_links()` operation.
5. If replay completed work, persist a new registry snapshot using optimistic version
   checking so the restored state and replayed links survive another restart.
6. Persist an immutable recovery receipt containing integrity results, replay outcomes,
   snapshot versions, and an explicit zero claim-status-change count.

A failed integrity check or unresolved outbox item raises `StartupRecoveryError`, carries
the durable failure receipt, and means the application must not expose the gateway as ready.
Pending outbox rows remain available for a later operator-controlled retry. A missing initial
snapshot is not treated as an empty valid state.

The recovery receipt is stored in `irrl_recovery_reports` with a SHA-256 digest and ordinary
SQLite update/delete protection. The digest detects accidental or unsophisticated tampering;
it is not a signature or remote trust anchor. Run recovery once per process before concurrent
gateway use. The coordinator's lock is process-local; multi-worker deployments must provide
a process-wide startup/maintenance lock and coordinate all registry readers during restore.

Recovery only restores registries and replays report-evidence links. It does not promote,
demote, or otherwise alter a scientific claim's TECT-X status. A reproduced build, a replayed
outbox item, or a successful recovery receipt is not a mathematical proof.
