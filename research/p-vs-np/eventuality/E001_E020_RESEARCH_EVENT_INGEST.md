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
