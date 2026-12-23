# M64 — Explicit Cross-Domain Correspondence Proposals

## Objective

Add a conservative representation for researcher-supplied correspondences between
patterns in different scientific domains. M37 already detects repeated exact
pattern/unit/scope keys. M64 addresses a different case: two domain-specific
patterns may be proposed as structurally related even when their names and
representations differ.

M64 does **not** infer that relationship. It makes the proposed mapping,
assumptions, evidence references, and preservation obligations explicit and
machine-checkable for completeness.

## Input contract

Each mapping is a JSON object containing:

- `mapping_id`: unique identifier within the submitted set
- `source_domain`, `target_domain`: distinct domain identifiers
- `source_pattern_id`, `target_pattern_id`: domain-owned pattern identifiers
- `relation`: ANALOGY, STRUCTURAL_CORRESPONDENCE, CANDIDATE_REDUCTION,
  INVARIANT_CANDIDATE, or CONTRAST
- `rationale`: why the proposer believes the relationship is worth testing
- `assumptions`: explicit assumptions required by the proposal
- `preservation_obligations`: properties that must be shown to survive the mapping
- `evidence_refs`: identifiers for the evidence motivating the proposal
- `proposer_id`: accountable proposal origin

## Behavior

1. Reject missing fields, empty assumptions/obligations/evidence, invalid JSON,
   unsupported relation labels, same-domain pairs, and duplicate mapping IDs.
2. Preserve each valid mapping as PROPOSED with a deterministic content digest.
3. Emit explicit next steps: expert definition review, assumption audit,
   preservation checks, independent reproduction, adversarial testing, and
   formalization of the exact claim.
4. Never transition a proof claim or report equivalence as established.

## Acceptance criteria

- Valid explicit cross-domain mappings are represented deterministically.
- Invalid or incomplete mappings fail closed.
- Duplicate IDs block every colliding record.
- Every result keeps `equivalence_established=false` and
  `theorem_verified=false`.
- Tests use synthetic fixtures and make no scientific discovery claim.

## Assurance boundary

A structurally complete mapping is only a reviewable research proposal.
A digest provides integrity checking, not proposer authentication. Evidence
identifiers are not authenticated sources. A relation label such as
CANDIDATE_REDUCTION is not a reduction proof. Equivalence requires a precise
statement, explicit assumptions, preservation of the relevant structure in
both required directions, and independent/formal verification as appropriate.

## Files

- `src/imia/cross_domain_correspondence.py`
- `tests/test_cross_domain_correspondence.py`
