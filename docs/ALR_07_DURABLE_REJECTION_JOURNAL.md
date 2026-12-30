# ALR-07 — Durable structured verifier rejection records

## Objective

Persist ALR verifier rejection outcomes through the existing Rust
`EventJournal`, without creating another event store or evidence registry.
The implementation is in `assurance/src/alr_eventuality.rs`.

## Contract

`AlrVerifierRejection` binds:
- a caller-supplied occurrence ID;
- the ALR-local eventuality identifier and structured rejection code;
- exact input and diagnostic SHA-256 digests;
- occurrence timestamp, source component, and optional full Git commit.

The append helper writes a two-record lifecycle: `CREATED → INVALID`.
The second record has `verification_status=FAILED`, a pending governance
decision, and explicit recovery instructions. The journal retains digest
references, not raw input or diagnostic content.

## Unknown-event handling

Known local identifiers in the declared ALR-EVT-001 through ALR-EVT-015
range are retained as local labels. An unknown local identifier is normalized
to local catch-all ALR-EVT-015 and its original identifier remains in the
event type. The canonical event ID remains `UNCLASSIFIED` in every case.
This deliberately blocks unreviewed local taxonomy from acquiring canonical
E001-E160 authority or a promoted lifecycle state.

## Failure and recovery semantics

- Invalid digest, malformed code, or malformed commit is rejected before any
  journal write.
- The journal remains append-only; existing records are not rewritten.
- The two appends are not a single filesystem transaction. If interruption
  occurs between them, the journal retains a CREATED-only incomplete occurrence.
  Recovery must preserve the original journal and use the established linked
  recovery procedure; it must not silently rewrite the record.
- The helper is an adapter API. Runtime invocation by the `verify-alr-evidence`
  CLI, structured persistence of CLI parse/semantic failures, and restart
  fault injection remain follow-up integration work.

## Authority boundaries

This records software-verifier outcomes only. It does not authenticate the
source, prove scientific truth, register independent reproduction, or authorize
TECT-X transitions. CampaignEvidenceRegistry, ResearchEventStore, and TECT-X
retain their existing distinct responsibilities.

## Verification

The focused workflow already runs:
`cargo test --manifest-path assurance/Cargo.toml --locked alr_eventuality::`.
New tests cover a normal structured rejection, unknown local event handling,
and fail-closed digest validation. The exact PR-head workflow and an
independent clean-checkout reproduction are pending; no PASS is claimed.
