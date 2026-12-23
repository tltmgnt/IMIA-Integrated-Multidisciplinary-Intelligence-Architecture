# Milestone 35 — Autonomous Proof Revalidation Execution & Evidence Reproduction Ω

## Objective
Execute the exact reviewed Lean artifact for a Milestone 34 queue item in two separately identified project environments, compare results and toolchain/dependency identities, and produce a non-promoting evidence envelope.

## Execution path
1. Caller starts a Milestone 34 queue item; this module requires REVALIDATION_IN_PROGRESS.
2. Caller supplies a reviewed Lean specification and two environment descriptors (distinct IDs and project directories).
3. The existing reviewed-specification runner validates source path/hash and executes `lake env lean`, including the theorem's `#print axioms` report.
4. Both runs are compared using the existing independent reproduction comparator: source, Lean version, dependency manifest, and formal-check status.
5. Extracted transitive axiom sets are compared separately; disagreement blocks the result.
6. An evidence digest is emitted for reviewer decision. Optional ProofRegistry integration registers the independent reproduction record without claim promotion.

## Evidence and outcomes
- READY_FOR_REVIEW means both Lean executions passed and the source, dependency/toolchain comparison, and axiom reports agree.
- REVALIDATION_BLOCKED captures failed, incomplete, mismatched, or divergent execution.
- The recommended lifecycle outcome is a reviewer aid only. This module does not call ProofLifecycleLedger.complete and does not change claim status.
- Each run's extracted axiom set is classified against a caller-supplied reviewed allowlist using the existing theorem-assurance policy function. The default allowlist is empty; unreviewed axioms block READY_FOR_REVIEW. Allowlist compliance is a governance check, not a proof of soundness.

## Security and limitations
- Lean execution uses the existing local `lake env lean` subprocess pathway and is not sandboxed. Only trusted reviewed artifacts may be executed.
- Distinct environment IDs and directories are caller-supplied identities; the module does not provision hosts or prove hardware/OS isolation.
- Dependency digests, Lean version, and project commit are caller-provided environment inventory and must be independently verified by deployment.
- No remote runner, CI provisioning, persistent scheduler, or automatic queue completion is added.
- Successful compilation establishes acceptance of the encoded declaration only; it does not prove statement-to-claim semantic equivalence or solve a research problem.

## Tests authored
Six focused tests cover queue-state gating, independent environment identity, successful evidence production, compilation failure, axiom disagreement, environment mismatch, and pre-execution source mismatch. Test execution and CI are reported separately.
