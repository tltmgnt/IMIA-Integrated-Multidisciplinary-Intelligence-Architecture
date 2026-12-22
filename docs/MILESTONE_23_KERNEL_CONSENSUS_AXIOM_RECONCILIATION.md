# Milestone 23 — Multi-Environment Kernel Consensus & Axiom Reconciliation Ω

## Purpose
Reconcile proof-check and axiom-audit evidence from at least three uniquely identified environments. Report source, Lean version, dependency-manifest, compiler, and axiom-set agreement.

## Consensus statuses
- `KERNEL_CONSENSUS_MATCH`: all required inputs match and every kernel check passed.
- `AXIOM_SET_DISAGREEMENT`: complete evidence but observed axiom sets differ.
- `ENVIRONMENT_DRIFT`: Lean version or dependency-manifest fingerprints differ.
- `SOURCE_DISAGREEMENT`: proof artifact hashes differ.
- `KERNEL_CHECK_DISAGREEMENT`: one or more formal checks did not pass.
- `CONSENSUS_INCOMPLETE`: required compiler, dependency, toolchain, or axiom evidence is absent or incomplete.

## Reconciliation
The engine records each environment's normalized axiom set, the union, intersection, and symmetric difference. This makes additional or missing axioms explicit instead of collapsing them into a pass/fail boolean.

## Registry
KernelConsensusEvidence is serialized in ProofRegistry, validated for unique IDs, distinct environment identifiers, supported status, and SHA-256 fields. Registering consensus never changes claim state.

## Limitations
The engine consumes supplied records; it does not run Lean or create runners. Environment IDs and isolation are not cryptographically attested. Matching axiom sets do not establish axiom-policy soundness, consistency, theorem-to-claim fidelity, or scientific truth. The comparison assumes each supplied axiom audit is itself trustworthy; future work should bind consensus to verified axiom-audit digests and provenance.

## Validation
Nine focused tests are authored. Test execution and CI status must be confirmed independently.
