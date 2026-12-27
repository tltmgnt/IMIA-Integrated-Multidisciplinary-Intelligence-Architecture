# P versus NP D12 — ResearchOS Evidence Certification

**Artifact:** IMIA-PVNP-D12-001  
**Status:** certification framework implemented; mathematical evidence pending  
**Claim state:** PROPOSED  
**Solution claim:** false

## Objective

D12 turns the D11 reproduction record into a fail-closed, auditable evidence-certificate contract. It binds a frozen mathematical statement to its exact quantifiers, assumptions, model, encoding, source commit, dependency digests, evidence artifacts, and independent review.

The certificate scope is deliberately narrow: **evidence integrity and declared scope only**. A passing certificate says that the referenced bytes match their digests, the source commit exists in the verifier's Git repository, all required evidence classes are represented, and the declared review/governance fields satisfy the contract. It does not establish that an argument is mathematically correct.

## Rust verifier

The read-only verifier is implemented in the existing Rust `imia-independent-review` crate:

~~~sh
cargo test --manifest-path rust/independent_review/Cargo.toml
cargo run --manifest-path rust/independent_review/Cargo.toml --bin verify-evidence-certificate -- . path/to/certificate.json
~~~

The verifier checks:

1. Certificate schema and fixed certificate scope.
2. Frozen statement digest, exact statement version, domain/quantifiers, assumptions, model, encoding, and intended scope.
3. Full lowercase source commit exists in the local Git object database.
4. Dependency names, versions, and SHA-256 digests are present.
5. Evidence identifiers are unique and every evidence artifact path is repository-relative, non-symlinked, and contained under the repository root.
6. Artifact bytes match their declared SHA-256 digests.
7. Every required evidence class is represented by at least one artifact.
8. Each evidence item declares its scope, independent method, observed result, and limitations.
9. Independent reviewer declarations, conflict status, statement-fidelity review, and evidence-scope review are present.
10. Automatic claim promotion and mathematical-validity assertion are explicitly false; human authorization remains required.

The verifier is read-only. It does not write a claim ledger, sign a reviewer's identity, execute Lean, rerun experiments, or independently prove a statement. A digest establishes byte identity, not trustworthiness or truth.

## Evidence classes and non-substitution rules

- **Computational reproduction:** finite or algorithmic output with exact inputs, environment, bounds, and logs. It is not an unrestricted theorem.
- **Formal replay:** kernel checking of the encoded Lean artifact and declared dependencies. It does not by itself establish statement fidelity.
- **Independent derivation:** a separate derivation with an independently documented method. A copied proof or rerun of the original program does not qualify.
- **Statement-fidelity review:** explicit comparison of the frozen statement against the formal/computational object, including quantifiers, domain, hypotheses, encoding, and cost model.

The certificate lists required evidence classes per claim. Missing class coverage blocks verification; one evidence class cannot stand in for another.

## Human governance

The verifier's successful output is:

- `CERTIFICATE_INTEGRITY: PASS`
- `EVIDENCE_SCOPE: VERIFIED_AS_DECLARED`
- `CLAIM_PROMOTION: NONE`
- `MATHEMATICAL_VALIDITY: NOT_ASSESSED`
- `HUMAN_GOVERNANCE: REQUIRED`

The independent review record must declare reviewer independence, conflict status, statement-fidelity review, evidence-scope review, and a review reference. These are attestations; the verifier does not authenticate a person's real-world identity. Human authorization is a separate governance action and is not performed by this CLI.

## P versus NP application

D12 creates six certification work items mapped one-to-one to D11-R01 through D11-R06. All remain blocked pending the actual independent evidence. The registry does not fabricate hashes, reviewer approvals, Lean outputs, derivations, or reduction artifacts.

In particular:
- D12-C03 cannot pass until D8-T1 is instantiated for a frozen machine model and encoding.
- D12-C04 cannot pass until a concrete total polynomial-time reduction to the fixed 3SAT encoding is independently reconstructed.
- D12-C06 cannot pass until the pinned Lean replay, declaration inventory, transitive axiom report, and statement-fidelity audit are supplied.
- No D11 case is marked reproduced by the existence of D12 tooling.

## Acceptance criteria

- Strict JSON Schema rejects unknown fields and malformed digests.
- Rust verifier rejects tampered bytes, missing required evidence classes, invalid source commits, unsafe paths, reviewer conflicts, and automatic-promotion settings.
- The verifier does not mutate campaign state.
- CI replay and artifact hashing are not reported as mathematical reproduction.
- Failures, discrepancies, and missing provenance remain visible.
- All six P-versus-NP certification cases retain pending/blocked status until evidence is actually supplied and independently reviewed.

## Conclusion

D12 provides a Rust evidence-integrity verifier and a ResearchOS certificate contract. It strengthens auditability and provenance without upgrading any mathematical claim. **No P=NP or P≠NP result is claimed.**
