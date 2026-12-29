# E001-E020 ResearchEventStore ingest bridge

## Scope

The Rust \`imia-cnf-assess\` executable reads the original DIMACS bytes, runs the
existing E001-E020 classifier, and emits a versioned JSON assessment report.
The Python \`imia.eventuality_ingest.persist_assessment\` adapter validates that
report and appends one assessment envelope to the existing
\`ResearchEventStore\` session. The store supplies its existing SQLite
transaction, append-only sequence, and SHA-256 hash-chain guarantees.

## Data flow

1. Rust reads the exact input bytes and computes the source SHA-256.
2. Rust classifies E001-E020 candidates without rewriting the input.
3. Rust emits \`imia-cnf-eventuality-assessment-v1\`; the report explicitly marks
   candidates as non-authoritative and evidence promotion as unauthorized.
4. The adapter validates schema, digest shape, event-ID scope, evidence fields,
   and the non-promotion boundary before writing.
5. A single \`CNF_INPUT_ASSESSMENT_RECORDED\` event retains the full candidate
   list, each unique occurrence ID, timestamp, source component, source digest,
   and explicit governance/evidence-resolution states.
6. The existing ResearchEventStore verifies and appends the event atomically.

## Authority boundaries

- **ResearchEventStore:** authoritative durable session-event history and
  integrity chain. No second database or event registry is introduced.
- **CampaignEvidenceRegistry:** not modified by this ingest path. Candidate
  evidence is not assumed to be registered or independently reproduced;
  \`campaign_evidence_resolution\` remains \`PENDING\`.
- **TECT-X:** not invoked to accept or reject a scientific claim. The event
  envelope records \`REVIEW_REQUIRED\`, \`claim_state_transition=NONE\`, and
  \`evidence_promotion=NOT_AUTHORIZED\`.
- **Rust assurance EventJournal:** remains a separate local lifecycle primitive,
  not silently treated as a substitute for ResearchEventStore.

## Failure behavior

The adapter validates the entire report before the one append call. Invalid
schema, unsupported IDs, malformed digests, missing evidence, or an attempt to
claim promotion fails before writing. ResearchEventStore rejects stale
sequences, wrong previous digests, and digest mismatches. A repeated assessment
is a new occurrence with fresh IDs; prior events are never overwritten.

## Verification

The focused Python tests cover append/reopen integrity, multiple occurrences,
out-of-scope IDs, malformed reports, promotion attempts, and append failure.
The Rust crate's all-target checks compile the new CLI; its existing classifier
tests continue to cover the E001-E020 detection logic.

## Explicit limitations / next gates

This increment establishes the Rust-to-ResearchEventStore observation path. It
does not resolve candidate references through CampaignEvidenceRegistry, create
EvidenceRecord instances, authorize TECT-X transitions, or mark any registry
coverage dimension PASS. Those require evidence artifact contracts, verified
identity/provenance, policy guards, and human governance. It is not a proof of
scientific claims or a P-vs-NP result.


## Governed evidence-review request (next integration slice)

`request_evidence_review` accepts only an already persisted assessment ID,
a caller-supplied existing `CampaignEvidenceRegistry`, a registered claim,
and evidence IDs that are both present in that registry and explicitly linked
to the selected claim. It resolves and validates each `EvidenceRecord`, retains
its record digest and source locator, binds the request to the assessment event
digest and selected candidate occurrence IDs, then appends one
`CNF_EVIDENCE_REVIEW_REQUESTED` envelope to the same `ResearchEventStore`.

This is a review-request queue record, not evidence registration or claim
acceptance. The registry remains caller-managed; the event records a digest of
the supplied registry state but does not claim that this in-memory object has
been durably snapshotted. No campaign execution record is fabricated. No
`SUPPORTED` or `REPRODUCED` transition is made. Human review, independent
verification, and the existing TECT-X governance gate remain required.


## IRRL handoff from a persisted evidence-review request

`IndependentReviewGateway.create_invitation_from_evidence_review_request`
bridges a verified `CNF_EVIDENCE_REVIEW_REQUESTED` event into the existing
IRRL invitation workflow. It re-reads and verifies the complete
ResearchEventStore session, resolves the assessment and selected candidate
occurrences, checks the claim statement and current registry-state digest, and
revalidates every referenced EvidenceRecord digest and provenance field.

The invitation dossier is pinned to the review-request event digest. A unique
SQLite source-key table prevents one review-request ID from creating multiple
IRRL invitations. The invitation remains a request for independent human
review: it does not change claim state, promote evidence, prove source
authenticity, or establish scientific truth. A changed registry requires a
new review request rather than silently reusing stale review context.


## Assessment-envelope hardening increment

The ingest adapter now treats the Rust JSON report as untrusted input and validates
the complete v1 envelope before allocating occurrence IDs or calling the store:

- exact top-level and candidate field sets (unknown fields fail closed);
- a bounded candidate count (1-20), unique E001-E020 IDs, and E001 presence
  for successfully parsed inputs;
- lowercase SHA-256 syntax for source and optional canonical digests;
- consistent status/parse-error/canonical-digest combinations;
- bounded evidence item count, per-item length, and total retained evidence
  (64 KiB maximum).

These checks protect the durable store from malformed, ambiguous, and
resource-amplifying report envelopes. They do not authenticate the Rust
executable or prove that a supplied report was generated from the claimed
source bytes. The event remains a candidate observation, and evidence promotion
remains unauthorized. Regression tests cover unknown fields, duplicate IDs,
inconsistent status, malformed digest, oversized evidence, and fail-closed
no-write behavior.


## Exact-source digest binding repair

persist_assessment now requires source_bytes and recomputes
SHA-256 from the exact original byte sequence before creating an occurrence or
appending to ResearchEventStore. A report whose claimed input digest differs
from those bytes fails closed with no event write. The CI vertical-slice
invocation now passes the same input.cnf bytes that the Rust CLI assessed.

This binds the report's claimed source identity to bytes supplied by the caller.
It does not cryptographically authenticate the Rust executable, prove that the
candidate list was honestly produced by that executable, or independently
recompute every E001-E020 classification in Python. Those remain separate
provenance and reproduction requirements.
