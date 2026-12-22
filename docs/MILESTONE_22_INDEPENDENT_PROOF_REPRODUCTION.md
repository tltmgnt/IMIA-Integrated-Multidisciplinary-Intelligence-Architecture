# Milestone 22 — Autonomous Independent Proof Reproduction Ω

## Objective
Compare a Lean proof-check record from a primary environment with a separately produced record from a second environment. Persist the comparison in ProofRegistry without changing claim state.

## Status model
- `INDEPENDENT_REPRODUCTION_MATCH`: both checks passed and source, dependency fingerprint, and Lean version match.
- `REPRODUCTION_MISMATCH`: source differs or either formal check did not pass.
- `DEPENDENCY_ENVIRONMENT_MISMATCH`: dependency fingerprint or Lean version differs.
- `REPRODUCTION_INCOMPLETE`: required evidence is absent.
- `TOOLCHAIN_UNAVAILABLE`: Lean version evidence is absent.

## Independence contract
The two environment identifiers must be distinct. Identifiers are caller-supplied assertions, not cryptographic proof of isolation. This milestone does not provision a second runner, attest runner identity, or create an OS-level sandbox. A future CI workflow must execute the two runs in separately provisioned jobs/runners and pass their resulting records to this comparator.

## Evidence
The comparator records source SHA-256, dependency-manifest fingerprint, Lean version, formal-check status, repository commit comparison, environment IDs, and a digest of the comparison. Registry serialization preserves the evidence.

## Assurance boundaries
A matching result supports reproducibility of the encoded Lean compilation under the compared recorded inputs. It does not establish theorem-to-claim semantic equivalence, mathematical consistency of axioms, correctness of dependency resolution beyond the supplied manifest fingerprints, scientific truth, or automatic TECT-X acceptance. Axiom-set output is not yet compared by this milestone.

## Validation
Eight focused tests are authored. They require execution in the repository test environment. No test or CI success is asserted by this document.
