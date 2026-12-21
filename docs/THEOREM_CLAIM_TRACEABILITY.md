# Theorem-to-Claim Traceability

## Purpose

This layer records a human-reviewed mapping between a Lean declaration and
an IMIA proof-registry claim. It addresses a critical boundary: Lean checks
the proposition encoded in the source file, not whether that proposition is
the same proposition the research program intended to establish.

## Approval rules

- A mapping can be approved only when the normalized theorem statement and
  registered claim statement match exactly after whitespace folding.
- A passed formal-check record is required for an APPROVED mapping.
- The reviewer, durable review-record identifier, rationale, and declared
  assumption IDs are retained.
- Unknown assumptions, unknown claims/checks, cross-claim check references,
  duplicate review IDs, and malformed registry state are rejected.
- A mismatched statement may be recorded as NEEDS_REVIEW or REJECTED, but
  cannot be approved.
- The artifact SHA-256 from the formal-check record is snapshotted into the
  mapping review.

Whitespace folding is deliberately conservative. It does not establish
logical equivalence, alpha-equivalence, translation correctness, completeness
of assumptions, or semantic fidelity. A human reviewer must inspect the
formal declaration, claim wording, definitions, quantifiers, domains, and
assumptions. More sophisticated theorem equivalence checking is not claimed.

## Example

```python
from imia.theorem_traceability import register_theorem_claim_mapping

reviewed = register_theorem_claim_mapping(
    registry,
    review_id="mapping-001",
    claim_id="claim-1",
    formal_check_id="lean-check-001",
    decision="APPROVED",
    reviewer="reviewer@example.org",
    review_record_id="review-log-001",
    mapping_rationale="The proposition and encoded declaration were reviewed.",
    assumption_ids=("assumption-1",),
)
```

The operation returns a new registry, adds the review ID to claim evidence and
provenance, and never changes the claim state. TECT-X remains responsible for
separate evidence-governance decisions. An approved mapping is traceability
evidence, not a proof of the broader scientific theory.
