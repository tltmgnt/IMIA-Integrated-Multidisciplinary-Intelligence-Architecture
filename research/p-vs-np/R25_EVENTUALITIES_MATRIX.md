# R25 — eventualities and acceptance matrix

**Track:** DRAT Semantic Conformance and Independent Adjudication  
**Status:** implementation in progress; each row carries its own evidence-based status.  
**Separation:** R25 is distinct from E25 (scalable SAT benchmark engine).

| ID | Eventuality | Required behavior | Evidence required | Status |
|---|---|---|---|---|
| R25-01 | Valid prefix | A valid derivation without completion is classified as prefix, never complete UNSAT | Minimal positive prefix fixture; all adapter outputs | PENDING |
| R25-02 | Complete refutation | Complete outcome requires valid derivation and profile completion condition | Valid UNSAT positive control and independent validation | PENDING |
| R25-03 | Invalid syntax | Syntax failures are distinct from semantic derivation failures | Isolated malformed-token and framing fixtures | PENDING |
| R25-04 | Invalid derivation | Parsed but semantically invalid operation is classified separately | Minimal invalid-addition/deletion fixtures | PENDING |
| R25-05 | Unsupported feature | Out-of-profile input is not called mathematically invalid | Explicit unsupported-feature fixture | PENDING |
| R25-06 | Inconclusive execution | Timeout, crash, missing output, and resource limit are not mapped to rejection or acceptance | Process fault-injection tests | PENDING |
| R25-07 | Profile identity | Every result names immutable grammar, semantics, and completion rule | Schema and identity mutation tests | PENDING |
| R25-08 | Checker identity | Every adapter records version, mode, source/binary identity, and environment | Reproducible checker inventory | PENDING |
| R25-09 | Raw-output preservation | Normalization never discards native output or exit metadata | Evidence round-trip and tampering tests | PENDING |
| R25-10 | No majority vote | Disagreement remains unresolved until semantic adjudication is evidenced | Adversarial disagreement test | PENDING |
| R25-11 | Deletion semantics | Multiplicity, unit deletion, absent deletion, and order follow declared profile | Rust multiplicity regression plus four exact-byte, three-checker R25 probes; pinned-reference outcomes require review before freezing semantics | IN PROGRESS |
| R25-12 | Terminal empty clause | Derivation validity and complete-refutation status are independent fields/conditions | Prefix vs complete paired fixture | PENDING |
| R25-13 | Independent implementations | Rust and C++ do not share the core checker implementation | Dependency/code audit and independent tests | PENDING |
| R25-14 | Formal soundness | Lean theorem states complete refutation implies unsatisfiability under explicit assumptions | Lean source and successful proof build | PENDING |
| R25-15 | Formal prefix distinction | Lean model does not infer UNSAT from prefix validity alone | Lean definitions and theorem/ countermodel | PENDING |
| R25-16 | Byte/model bridge | Any claim connecting byte parser to formal semantics has an explicit proof or is marked unverified | Refinement proof or documented trust boundary | PENDING |
| R25-17 | Evidence integrity | Formula/proof bytes and all artifacts have recomputable digests and safe paths | Manifest validator and mutation tests | PENDING |
| R25-18 | Disagreement minimization | Minimized cases preserve original case and derivation history | Reproducer and parent/child hashes | PENDING |
| R25-19 | Independent reproduction | A clean runner reproduces classifications and verifies artifact manifest | Hosted replay report and artifact inspection | PENDING |
| R25-20 | Novelty discipline | Claims are mapped against direct prior art and narrowed accordingly | Reviewed prior-art matrix | PENDING |

## R25-11 implementation progress

- Added `r25_deletion_probes` to the deterministic profile-conformance evidence. The four probes cover one/two/three deletions of duplicated source clauses and deletion of a source unit clause.
- Probe records preserve exact CNF/proof SHA-256, pinned DRAT-trim `-f` output, C++17 and Rust output, exit codes, and the explicit status `PENDING_REVIEW_NO_EXPECTED_VERDICT`.
- Added a Rust regression test proving the current Rust database removes one duplicate occurrence per deletion and reports the third deletion as absent.
- These are probe and implementation-regression results, not yet a frozen normative profile decision. Exact-head CI and artifact review are still required.
- Reference-verdict parsing now accepts only one complete `s VERIFIED` or `s NOT VERIFIED` line. Missing, malformed, embedded, or contradictory markers remain inconclusive; regression tests cover these cases. Exact-head execution is pending.

## Exit rules

- No row is complete because code exists; exact-head tests and retained evidence are required.
- A checker majority is not an adjudication rule.
- Reference checker output is preserved as evidence, not treated as the definition of semantics.
- A passing finite corpus does not establish unrestricted checker correctness.
- Lean theorems must state their assumptions and must not be represented as verifying the executable parser unless a refinement bridge is proved.
- No result in this track establishes P = NP or P ≠ NP.
