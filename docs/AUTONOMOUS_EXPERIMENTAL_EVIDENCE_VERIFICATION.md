# IMIA M39 — Autonomous Experimental Evidence Verification & Scientific Result Adjudication Ω

## Purpose

M39 consumes a completed M38 execution-monitoring report and assembles a gated review package. It separates raw submitted observations from evidence that has received source-artifact, measurement, protocol, statistical, reproducibility, and competing-explanation review.

## Inputs

- M38 report using `imia.experimental-execution-monitoring/1.0`, in `COMPLETED_PENDING_REVIEW` state and `RAW_EXECUTION_EVIDENCE_PENDING_VERIFICATION` governance state.
- External artifact-verification attestations, keyed by exact artifact reference and SHA-256 digest. Each record includes verifier, timestamp, method, byte length, and `VERIFIED_BYTES_MATCH` status.
- One measurement review for every observation, including reviewer, instrument, unit check, and status.
- Protocol-compliance review that explicitly enumerates every deviation ID.
- Statistical review bound to an analysis plan and dataset digest, including estimate and confidence interval when marked VERIFIED.
- Reproducibility review with a referenced reproduction artifact and digest.
- Competing-explanations review with one or more explicit alternatives and assessments.

## Adjudication gates

A package reaches `VERIFIED_EVIDENCE_PENDING_ADJUDICATION` only when all source artifact attestations match the submitted artifact references/digests, every measurement is marked VERIFIED with a passing unit check, protocol compliance is confirmed and all deviations are resolved or accepted with rationale, statistical review is VERIFIED, reproduction is reported as REPRODUCED, and every listed competing explanation is assessed as DISFAVORED.

Otherwise the state remains `INCOMPLETE` or `INCONCLUSIVE`. The output is a recommendation package for human scientific adjudication, not an accepted result.

## Trust boundaries and limitations

**M39 validates supplied attestations and internal consistency; it does not independently validate the external world.** Artifact bytes are not fetched or recomputed by this module. An external trusted ingestion/verifier service must actually receive the bytes, compute the digest, and issue the verification record. The M39 module checks that record's fields and that its artifact reference and digest match the M38 observation.

Likewise, measurement review, ACTUAL-origin designation, statistical results, and reproduction status are reviewer/submitter assertions. This module does not query instruments, recalculate statistical estimates from raw data, execute a replication, or prove that all alternative explanations have been identified. A digest establishes identity/integrity only relative to the bytes that were hashed; it does not establish scientific validity.

## Governance invariants

- No `SUPPORTED` state is emitted.
- `scientific_claim_accepted`, `hypothesis_updated`, and `tect_x_transition_authorized` remain false.
- The package cannot authorize an intervention or promote a hypothesis.
- A complete package is sent for human scientific adjudication.
- Reports are recorded in an append-only SQLite ledger with a SHA-256 hash chain.

## Files

- `src/imia/autonomous_experimental_evidence_verification.py`
- `tests/test_autonomous_experimental_evidence_verification.py`

## Test coverage

The test suite covers M38 schema/state compatibility, chronology, source digest syntax and external attestation matching, measurement completeness and unit checks, deviation review, statistical interval validation, reproduction, competing explanations, governance non-promotion, upstream binding, and ledger integrity. Tests are authored but must be executed in the repository's supported environment/CI before being represented as passing.
