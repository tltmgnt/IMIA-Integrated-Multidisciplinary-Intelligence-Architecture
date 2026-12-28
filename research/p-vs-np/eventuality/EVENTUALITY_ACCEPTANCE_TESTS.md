# Eventuality acceptance test specification

## Gate A — catalog integrity

- Parse EVENTUALITY_CATALOG.json and EVENTUALITY_CATALOG.schema.json.
- Run the eventuality-catalog-validation workflow on the exact head commit.
- Assert schema ID and exactly 160 unique IDs E001–E160.
- Assert every event includes domain, trigger, precondition, response, proposed transition, evidence, failure response, recovery and terminal disposition.
- Validate emitted event records against EVENT_SCHEMA.json using a Draft 2020-12 validator.
- Reject duplicate/unknown IDs, missing fields and unknown dispositions.

## Gate B — lifecycle safety

- Reject solver SAT to VERIFIED_SAT without independently checked witness.
- Reject solver UNSAT to VERIFIED_UNSAT without supported certificate checked against exact CNF.
- Reject stale workflow evidence as current-head PASS.
- Reject claim promotion from CI, finite benchmark results or unverified solver output.
- Reject illegal transitions and preserve attempted transition as an event.
- Permit terminal ERROR, TIMEOUT, CANCELLED, INVALID, UNVERIFIED and INCONCLUSIVE without false success.

## Gate C — event behavior

For every implemented critical event, test detection, classification, handling, evidence persistence and recovery/terminal path. Include positive, negative, malformed, boundary and adversarial fixtures. Assert raw artifacts and exact commit/input identities remain linked.

## Gate D — cross-component behavior

- Rust event registry/controller rejects invalid transitions.
- C++ witness verifier remains independently built and does not depend on Rust internals.
- Lean obligations cover explicitly stated transition invariants; compilation alone is not implementation correspondence.
- CampaignEvidenceRegistry remains authoritative for independent reproduction and claim dependencies.

## Gate E — exact-head CI and governance

Run all required checks on exact PR head. Any new commit makes previous head checks stale. Failed critical checks block merge and claim promotion. Append workflow run IDs, job conclusions and commit SHA to continuity evidence. Keep PR draft until gates pass and interface review is complete.

Current status: specification files are being added. Catalog/document/schema presence is not executable event coverage. No event is PASS until implementation and test references exist at an exact commit. UNSAT certificate verification remains an open structural gap.
