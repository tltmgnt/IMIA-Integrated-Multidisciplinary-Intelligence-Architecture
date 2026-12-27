# P versus NP D11 — Independent Reproduction Protocol

**Artifact:** IMIA-PVNP-D11-001  
**Status:** reproduction protocol and pending-case registry  
**Claim state:** PROPOSED  
**Solution claim:** false

## Objective

D11 defines how a candidate intermediate mathematical result is independently reconstructed from a frozen statement, explicit assumptions, dependencies, source artifacts, and pinned toolchains. Reproduction must be performed by a checker or researcher independent of the originating derivation. Merely rerunning the original script, CI workflow, or proof build is a replay, not independent mathematical reproduction.

D11 deliberately separates four evidence classes:

1. **Computational reproduction:** an independent implementation reconstructs the same finite or algorithmic result under declared inputs and bounds.
2. **Formal replay:** a pinned Lean toolchain checks a formal artifact and its declared dependencies. This verifies the encoded statement relative to the kernel and axioms; it does not alone establish statement fidelity.
3. **Independent derivation:** a separate proof or derivation reconstructs the result without relying on the originating proof steps.
4. **Statement-fidelity review:** a reviewer checks that the formal or computational object is exactly the intended theorem, language, model, encoding, and quantifiers.

These classes are complementary and are not interchangeable. A Rust test is not a Lean proof. A Lean build is not independent reconstruction. A finite computation is not an unrestricted theorem.

## Frozen reproduction package

Every candidate must be frozen before an independent reproduction attempt. The package must include:

- Stable reproduction ID and exact claim/theorem ID.
- Exact statement text or canonical statement digest; domain and all quantifiers.
- Explicit assumptions, definitions, encoding, malformed-input convention, model, and size/cost measure.
- Dependency list with exact versions and source commit identifiers.
- Originating proof or computation artifact, commands, toolchain versions, and expected outputs.
- Independent reproduction method that is not a copy of the originating implementation or proof path.
- Predeclared success criteria, falsification conditions, and acceptable numerical tolerances where relevant.
- Full logs, exit status, output digests, environment fingerprint, reviewer, and limitations.

A reproduction attempt must not silently change the statement, assumptions, encoding, model, or quantifiers. If any must change, create a new versioned claim and record the relationship.

## Reproduction state machine

| State | Meaning | Promotion rule |
|---|---|---|
| NOT_STARTED | No independent attempt has been made | Default for pending candidates |
| IN_PROGRESS | Independent attempt is active | No claim promotion |
| REPRODUCED_SAME_RESULT | Independent method obtained the declared result within frozen criteria | Supports only the exact scope reproduced |
| REPRODUCED_WITH_DIFFERENCES | Result differs; discrepancy dossier required | No promotion until reconciled |
| FAILED | Attempt failed or falsified a declared condition | Preserve complete failure evidence |
| BLOCKED | Missing dependencies, unavailable toolchain, or underspecified statement | Keep blocked; do not infer success |
| REVIEWED | Independent result and scope reviewed by a second reviewer | Does not alone mean theorem proved |

Allowed transitions are explicit and fail-closed: `NOT_STARTED → IN_PROGRESS | BLOCKED`; `IN_PROGRESS → REPRODUCED_SAME_RESULT | REPRODUCED_WITH_DIFFERENCES | FAILED | BLOCKED`; `REPRODUCED_SAME_RESULT → REVIEWED`; `REPRODUCED_WITH_DIFFERENCES → IN_PROGRESS | REVIEWED`; and `BLOCKED → IN_PROGRESS`. `FAILED` and `REVIEWED` are terminal for that attempt. Retrying a failed or reviewed attempt creates a new append-only attempt record linked to the prior record; it never overwrites the earlier evidence. Every transition records actor, timestamp, rationale, and evidence reference in the reproduction history.\n\nA reproduced finite computation remains finite. A formal replay remains scoped to the formalized declaration. Only a complete proof of the exact unrestricted statement, independently reconstructed and reviewed, may enter the proof-review path. D11 does not automatically promote any claim to PROVED_LEMMA.

## Reproduction cases

- **D11-R01 — D10 registry structure:** independently validate route/theorem/attack references, reciprocal edges, and branch separation. This is software-structure evidence only.
- **D11-R02 — D7-to-D8 lower-bound quantifier normalization:** independently reconstruct both implications between the constant-strengthened and canonical circuit lower-bound formulations. This is an arithmetic/quantifier lemma, not the lower-bound theorem.
- **D11-R03 — D8-T1 machine-to-circuit bridge:** independently instantiate a specific deterministic machine model, encoding, output convention, and circuit construction with an explicit size bound. The schema alone is insufficient.
- **D11-R04 — D8-T3 reduction bridge:** independently verify a concrete total polynomial-time many-one reduction to the fixed 3SAT encoding, including yes/no preservation and output-size bounds.
- **D11-R05 — D8-T4 polynomial composition:** independently derive the runtime and intermediate-output-length bounds with explicit constants and exponents.
- **D11-R06 — D5 Lean assurance:** independently replay the formal declarations under pinned Lean/Mathlib, enumerate declarations and transitive axioms, and compare the encoded statements with the intended mathematical claims.

D11-R01 is recorded as REPRODUCED_SAME_RESULT for registry structure only, based on the separate Rust implementation, adversarial unit tests, and exact-head CI. Its second-person statement-fidelity review remains pending. D11-R02 is recorded as REPRODUCED_SAME_RESULT with second-person statement-fidelity review pending; D11-R03 remains IN_PROGRESS. Its generic truth-table/DNF semantic theorem has passed pinned Lean compilation, but gate-level circuit construction, concrete transition instantiation, configuration correspondence, unrolling semantics, uniform generation, and FinTM2 transfer remain open. D11-R04 through D11-R06 remain NOT_STARTED. A case's presence or CI execution is not evidence that an open theorem or bridge has been reproduced.

## Independent reproduction procedure

1. Freeze the statement, assumptions, dependencies, source commit, and expected result.
2. Give the package to an independent reviewer or separate implementation path without relying on the originator's hidden intermediate steps.
3. Reconstruct from the frozen definitions and verify each dependency.
4. Run adversarial checks from D9, including quantifier weakening, encoding mismatch, model leakage, reduction defects, and formalization drift.
5. Compare outputs and proof obligations; preserve discrepancies and failures rather than overwriting them.
6. Have a second reviewer inspect statement fidelity, toolchain/axiom trust, and the exact scope of the reproduced result.
7. Issue a reproduction record with status, scope, limitations, and evidence references. Claim-state changes remain human-reviewed and fail-closed.

## Toolchain boundaries

- Rust is the preferred executable language for independent parsers, certificate checkers, deterministic replay tools, and performance-sensitive reproduction adapters where the repository's executable architecture supports it.
- Lean is used for formal theorem statements and kernel-checked proof artifacts.
- Python tests may validate schemas, registries, and orchestration metadata; they do not replace Rust runtime validation or Lean proof checking.
- Independent implementations should avoid sharing the same core algorithm where algorithmic independence is part of the claim.
- Record compiler/toolchain versions, dependency lockfiles, build flags, platform, seeds, and deterministic settings.

## ResearchOS evidence record

Each reproduction record must capture:

`record_id`, `claim_id`, `evidence_class`, `reproduction_state`, `statement_version`, `statement_digest`, `assumptions`, `domain_and_quantifiers`, `encoding_and_model`, `source_commit`, `dependency_digests`, `originating_artifact`, `independent_method`, `toolchain`, `commands`, `environment_fingerprint`, `expected_result`, `observed_result`, `exit_status`, `artifact_digest`, `falsification_checks`, `limitations`, `reviewer`, and `independent_review_reference`.

Missing fields are not silently defaulted to success. Unknown or conflicting evidence leaves the record NOT_STARTED, BLOCKED, or REPRODUCED_WITH_DIFFERENCES, as appropriate.

## Acceptance criteria

- Every reproduction record has a unique ID and a resolvable claim/theorem identifier.
- Each pending case has a frozen scope, method, and explicit non-claim boundary.
- Reproduction states are restricted to the enumerated state machine.
- Independent reproduction is distinguished from CI replay and same-implementation reruns.
- Failed, blocked, and discrepant attempts remain in the registry.
- D9 attacks are attached to relevant cases.
- No automatic promotion is enabled.
- D11 tests validate the registry and schema without asserting that an open theorem has been proved.

## Conclusion

D11 creates a reproducible evidence contract and identifies the first independent reconstruction targets. It does not report completed independent mathematical reproductions and does not resolve P versus NP. **No P=NP or P≠NP result is claimed.**
