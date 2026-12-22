# IMIA Milestone 219 — Cross-Problem Knowledge Transfer Engine

## Objective

Represent, govern, and audit proposed transfer of research methods across the six Millennium Problem campaigns. A transfer is a testable research hypothesis about method applicability, not a transfer of theorem truth.

## Transfer record

Each immutable `KnowledgeTransfer` records:
- source and target problem IDs (which must differ and belong to the six-problem registry);
- transfer type, source artifact reference, and source revision;
- rationale, explicit applicability assumptions, target validation plan, and creation timestamp;
- state-specific evidence references for mapping, target testing, independent reproduction, and adjudication.

Supported method classes are lemma patterns, proof techniques, computational methods, formalization strategies, counterexample patterns, and data/benchmark methods.

## Evidence-gated lifecycle

`PROPOSED → MAPPED → TARGET_TESTED → INDEPENDENTLY_REPRODUCED → ACCEPTED_FOR_REUSE`

Each forward transition advances exactly one step and requires a non-empty evidence reference. Acceptance additionally requires an adjudication reference. Rejected, inconclusive, and blocked are terminal outcomes; rejection requires a reason.

`ACCEPTED_FOR_REUSE` means only that the method is approved for reuse under the documented assumptions. It does not validate any target theorem, prove a target claim, or inherit the source campaign's proof status.

## Portfolio ledger

The deterministic ledger reports counts by lifecycle state, source/target pair counts, and campaigns with no incoming or outgoing transfer records. The ledger is content-addressed with SHA-256 integrity validation. The implementation rejects duplicate transfer IDs and endpoints outside the selected campaign set.

## Epistemic and security boundaries

- References are caller-supplied identifiers. Their presence is not authentication, cryptographic verification, or proof of source quality.
- Independent reproduction is represented by a distinct reference, but the module does not execute experiments or verify the reproducer's independence.
- Adjudication is recorded, not performed by this module.
- No transfer can mutate proof validity or theorem resolution: `NOT_VERIFIED`, `NOT_ASSESSED`, and `claim_state_mutated=False` are invariant.
- The ledger is deterministic and auditable, not a scientific inference engine and not a claim that any Millennium Problem is solved.

## Tests

The synthetic unit suite covers schema validation, cross-problem constraints, duplicate IDs, sequential evidence gates, missing evidence, terminal states, accepted-for-reuse semantics, portfolio counts, digest tampering, and proof-state invariants.
