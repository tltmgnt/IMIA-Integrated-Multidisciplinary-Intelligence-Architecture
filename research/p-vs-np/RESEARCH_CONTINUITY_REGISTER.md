# P vs NP Research Continuity Register

**Register status:** INTEGRATION BASELINE — 2026-12-26  
**Mathematical target:** OPEN  
**Solution claimed:** No

This register connects the repository's earlier P vs NP campaigns, theorem/obligation records, manuscript work, source reviews, and Lean/Rust CNF engineering. It is a navigation and provenance layer, not a new mathematical result. Statuses below describe the referenced artifacts and their declared scope; they do not promote claims.

## 1. Canonical target and epistemic boundary

The target is the standard Boolean/Turing-machine question P =? NP. The repository's canonical starter workspace is [research/millennium/p-vs-np.json](../millennium/p-vs-np.json), and the working research workspace is [README.md](README.md) with [CLAIM_REGISTER.json](CLAIM_REGISTER.json).

Established background already registered:

- `PNP-FACT-001`: P is a subset of NP.
- `PNP-FACT-002`: SAT is NP-complete under polynomial-time many-one reductions.
- `PNP-FACT-003`: P = NP iff SAT has a deterministic polynomial-time decision algorithm.
- `PNP-CONJ-001`: a reduction-robust SAT structural invariant may support useful classification; this remains PROPOSED and carries no general complexity consequence without a separately proved implication theorem.

The Millennium workspace has an explicit open target root `p-vs-np-target-theorem` and starter obligations `p-vs-np-starter-01` through `p-vs-np-starter-03`. The Paper1 evidence ledger separately records `PNP-01` through `PNP-04`, all OPEN. These are distinct identifiers in distinct ledgers; do not silently merge or rename them.

## 2. Prior campaign and manuscript lineage

| Artifact | Role in the research history | Current continuity disposition |
|---|---|---|
| [Six-campaign P vs NP record](../cycles/2026-12-25-open-ended-six-campaign/p-vs-np.md) | Prior campaign summary; records Boolean target as open and discusses arithmetic VP/VNP separately | Historical campaign record; retain as provenance |
| [Millennium workspace](../millennium/p-vs-np.json) | Target theorem, starter obligations, dependency root, governance | Canonical target/obligation entry point |
| [P vs NP workspace README](README.md) | Main research route and assurance boundaries | Active research index |
| [Definitions](DEFINITIONS.md) | Complexity definitions and quantifier discipline | Reuse; freeze model and encoding before any proof claim |
| [SAT structural analysis](SAT_STRUCTURAL_ANALYSIS.md) and [experiment design](SAT_EXPERIMENT_DESIGN.md) | Structural SAT route and empirical protocol | Reuse as experiment design; outputs and evidence linkage still required |
| [Circuit complexity](CIRCUIT_COMPLEXITY.md) | Circuit lower-bound route | Parallel research route; no target lower bound claimed |
| [Proof complexity](PROOF_COMPLEXITY.md) | Proof-system route | Parallel research route; bridge to P vs NP remains an obligation |
| [Verification to computation](VERIFICATION_TO_COMPUTATION.md) | Constructive route | Parallel research route; no polynomial-time algorithm established |
| [Working manuscript](manuscript/P_VS_NP_RESEARCH_PAPER.md) | ResearchOS/TECT programme manuscript | Working draft, not a solution paper |

### Paper1 argument, candidate, evidence, and review records

- [Argument programme](../paper1/arguments/p-vs-np.md): unrestricted mathematical routes; explicitly no equality or separation proof.
- [Candidate record](../paper1/candidates/p-vs-np.json): `RESEARCH_HYPOTHESIS_NOT_PROOF`; primary obligation `PNP-03`; argument and formal proof not submitted; independent reproduction NOT_STARTED; human review NOT_REVIEWED.
- [Development plan](../paper1/development/p-vs-np.json): `DEVELOPMENT_PLAN_NOT_PROOF`; preserves both constructive SAT and lower-bound routes, model/uniformity conditions, barriers, and falsification conditions.
- [Evidence ledger](../paper1/evidence/p-vs-np.json): `ARGUMENTS_SUBMITTED_REQUIRES_REVIEW`; the retained Cook–Levin item is a partial established result only, has no target obligations discharged, and is not independently reviewed. The frozen Clay statement has byte-integrity evidence only and is pending second human review.
- [Proof-obligation ledger](../paper1/obligations/p-vs-np.json): `NOT_A_PROOF`; established SAT NP-completeness licenses the SAT/P equivalence, not a solution.
- [Independent review dossier](../paper1/review/dossiers/p-vs-np.md): `NOT REVIEWED — work packet only`; no reviewer, decision, signature, or mathematical conclusion is asserted.
- [Cook 1971 source review](../paper1/W27_43_COOK_1971_P_VS_NP_SOURCE_REVIEW.md): claim-scoped review of Cook's theorem and computation-encoding proof; it is not a P vs NP separation.

## 3. Reusable Lean/Rust CNF engineering

These W27 artifacts form an existing implementation and verification chain. Reuse them; do not recreate equivalent parsers or certificate checkers without a documented gap.

| Work item | Existing artifact | What it contributes | Boundary |
|---|---|---|---|
| W27.54 | [Concrete CNF certificate checker](../paper1/W27_54_CONCRETE_CNF_CERTIFICATE_CHECKER.md) | Lean finite CNF semantics and assignment-verifier correctness theorems | Finite certificate semantics; not a polynomial-time SAT algorithm |
| W27.57 | [Rust CNF companion](../paper1/W27_57_RUST_CNF_COMPANION.md) | Rust encoding/decoding, evaluation, well-formedness, assignment checking, tests | Executable implementation; not a formal proof of all Rust executions |
| W27.59 | [Lean/Rust fixture bridge](../paper1/W27_59_LEAN_RUST_CNF_FIXTURE_BRIDGE.md) | Lean-generated finite fixtures checked by Rust | Differential checks over committed fixtures; not a general refinement theorem |
| W27.61 | [Rust/Lean semantic correspondence](../paper1/W27_61_RUST_LEAN_SEMANTIC_CORRESPONDENCE.md) | Side-by-side semantic contract and existing Lean theorem evidence | Correspondence evidence; do not overstate as complete machine-checked refinement |
| W27.67 | [Validated CNF decoding contract](../paper1/W27_67_VALIDATED_CNF_DECODING_CONTRACT.md) | Separates syntax-only decoding from well-formed decoding; rejects out-of-range indices | Parser acceptance contract; not a complexity result |

The correct engineering boundary remains: Rust is the executable stack for parsing, deterministic graph construction, experiments, and certificate checking; Lean carries formal definitions and proofs. Rust tests, fixture comparisons, and Lean kernel checks are different evidence classes and must remain separately identified.

## 4. New SAT structural graph baseline — integration pending

[PR #886](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/886) proposes `rust/imia-cnf/src/structural.rs`, exported from the existing `rust/imia-cnf` crate. It constructs primal, dual, and incidence simple graphs from a well-formed CNF, with deterministic adjacency, counts, degrees, connected components, and unit tests.

**As of this register:** PR #886 is open and not merged. Its original CI run exposed Rust formatting failures in the Rust companion and Lean-to-Rust fixture bridge. Formatting corrections were committed to the PR branch; the subsequent workflow result must be rechecked before this baseline is marked CI-validated. Therefore this register treats the module as a proposed integration, not as part of the merged `main` implementation.

If/when merged, connect its graph outputs to the existing CNF representation and W27.54–W27.67 chain. Do not report treewidth, h-modularity, consensus/conflict width, OBDD width, solver performance, FPT behavior, or complexity separation as implemented by this PR.

## 5. Arithmetic VP/VNP is a related but separate line

The 2026-12-25 campaign and Paper1 evidence ledger record a formalized arithmetic-complexity result concerning VP/VNP as related external evidence. The repository explicitly classifies it as **not Boolean P vs NP**. No transfer theorem is recorded. Do not transfer an arithmetic circuit separation to Boolean P ≠ NP by analogy.

## 6. Continuity gaps and next obligations

1. **Unify provenance, not theorem identities.** Keep the separate identifiers in the Millennium workspace, P vs NP claim register, and Paper1 evidence ledger; add explicit cross-links rather than renaming them.
2. **Complete target statement review.** Obtain the second human review of the frozen Clay statement transcription; current byte-integrity verification does not establish transcription correctness.
3. **Repair and validate PR #886.** Recheck all latest workflow runs after the formatting commits. Only after merge should the graph module be called part of the mainline reusable implementation.
4. **Create a machine-readable experiment evidence record.** For every CNF dataset and graph output, bind input digest, formula normalization, graph convention/version, toolchain, command, seed/budget where applicable, raw output digest, and independent replay status.
5. **Connect graph measurements to the ResearchOS evidence ledger.** Keep primal, dual, and incidence measures distinct. Compare against published width/structure baselines; specify decomposition input cost and algorithm/certificate boundaries.
6. **Prove any proposed bridge.** A structural statistic or bounded experiment does not imply SAT tractability or a P vs NP result. Any implication to the unrestricted target needs a separately stated theorem with complete quantifiers and reduction proof.
7. **Maintain both directions.** Preserve the P = NP constructive algorithm route and P ≠ NP lower-bound route; neither is privileged by the current evidence.

## 7. Promotion policy

No status is promoted by this continuity document. The Boolean P vs NP target remains OPEN. No candidate proof, unrestricted lower bound, polynomial-time SAT algorithm, independent reproduction, or Millennium solution is claimed. A successful CI run validates only the relevant software workflow; it does not validate a mathematical theorem.


## 8. P vs NP evidence-capture protocol — proposed

The new [Evidence Protocol](EVIDENCE_PROTOCOL.md) and [machine-readable evidence-record schema](P_VS_NP_EVIDENCE_RECORD.schema.json) define a claim-linked record for mathematical derivations, formal proofs, literature reviews, computational experiments, counterexamples, independent reproductions, and human reviews.

The protocol adds no parallel claim-state authority. It requires exact claim text and digest, branch, model/encoding/quantifiers, assumptions, provenance, raw result artifacts, limitations, reproduction differences, and review disposition. It explicitly separates integrity checks, formal compilation, empirical repeatability, and mathematical entailment.

**Disposition:** protocol and schema are on `main`. PR #975 added a read-only record validator that checks the schema, exact claim linkage, optional obligation linkage, statement digests, supplied artifact bytes, and duplicate IDs. Its exact head commit passed the full Python test suite and the P vs NP equivalence test in CI before merge. Validation does not register evidence or promote claims. No existing experiment has been retroactively certified, no independent reproduction is asserted, and no P vs NP obligation is discharged by these files.


## 9. SAT experiment capture — implementation under review

PR #976 adds a typed Rust SAT experiment manifest in the existing `rust/imia-cnf` crate, plus a JSON Schema and capture contract. The manifest is intended to retain dataset source/version/license, exact input digest, normalizer, formula counts and width histogram, solver source revision/command/configuration, execution environment and resource limits, raw stdout/stderr/result artifacts, and explicit limitations.

The Rust validator checks metadata consistency, formula histogram totals, timeout/outcome consistency, and artifact digests only against bytes supplied by the caller. It does not fetch URIs or execute solvers. A separate formula-validation method checks counts and well-formedness against a parsed CNF.

Independent reproduction remains delegated to the existing CampaignEvidenceRegistry; this manifest does not create a second reproduction or claim-state system. Synthetic unit-test fixtures are software tests, not empirical SAT evidence. Finite SAT/UNSAT runs do not establish unrestricted P vs NP results.

**Disposition:** PR #976 is a proposed engineering capture layer. Rust CI, schema validation, and integration review must pass before this is considered part of the mainline evidence pipeline.


### PR #976 follow-up — Rust formatting and parsed histogram correspondence

- Repair commit: `b9cc41e5fdc0c17ca04507750233ddf5ec243df0`.
- Baseline failure evidence at `f874fc03fc79fc0ccbdaf3e7bbe771a2d425c149`: Rust CNF workflow run `52216352772`, job `161471738332`; Lean-to-Rust fixture bridge run `52216352710`, job `161471737892`.
- Observed root cause: both jobs stopped at `cargo fmt -- --check`; the new `experiment.rs` source did not conform to rustfmt output. The Lean fixture exporter itself completed successfully in the bridge job. Rust tests and Clippy were skipped after the formatting gate failed.
- Repair: applied the stable toolchain's exact rustfmt diff from the failing job log. Added a parsed-CNF clause-width histogram comparison to `validate_against_formula`, because aggregate clause/literal totals alone permit a different width distribution to be recorded. Added a regression fixture whose histogram has the same aggregate totals but the wrong distribution.
- No workflow definitions or existing checks were weakened. No Lean theorem or P-vs-NP claim was changed.
- Verification status at this entry: formatting repair and regression test are committed; exact-head CI rerun, test execution, Clippy, schema validation, and independent reproduction remain pending. Status: **FURTHER TESTING**.
- Interpretation boundary: artifact digest agreement establishes byte integrity only; synthetic fixtures are software tests, not empirical SAT evidence; finite SAT outcomes do not establish P = NP or P ≠ NP.


### PR #976 follow-up — SAT/UNSAT guarded-match fallthrough

- Diagnostic revision: `20181eaf5dc9f27d8feb95020f37e386707354a1`; Rust CNF run `52216910686`, job `161473544358`.
- Result: formatting passed; Rust tests reported 51 passed and 3 failed. Clippy was skipped because the test step failed.
- Root cause: in Rust, a match arm with a guard that evaluates false does not accept the pattern; matching continues to later arms. The prior `"SAT" | "UNSAT" if invalid_condition => error` arm therefore fell through to the catch-all error arm for valid SAT and UNSAT results.
- Repair: split SAT/UNSAT and TIMEOUT into unconditional outcome arms with validation inside each arm. Valid SAT/UNSAT now proceed without falling through; invalid exit/timeout combinations still produce errors. Existing valid-fixture tests exercise the successful path; timeout mismatch test exercises the negative path.
- The earlier histogram correspondence regression remains in place. Exact-head tests, Clippy, bridge validation, and repository-wide CI must pass before acceptance.
- Status: **FURTHER TESTING**. No independent empirical SAT reproduction is claimed; no P-vs-NP conclusion follows.


### PR #976 follow-up — independent C++ SAT witness checker

- Added `cpp/imia-cnf/verify_sat.cpp`, a standalone C++17 DIMACS parser and satisfying-assignment verifier. It independently checks literal bounds, header clause counts, complete assignments, and clause satisfaction; it does not call the Rust crate.
- Added positive and adversarial fixtures in `cpp/imia-cnf/tests/test_verify_sat.sh`: valid SAT witness, rejected UNSAT status-only output, rejected non-satisfying assignment, rejected out-of-range formula literal, and rejected incomplete assignment.
- Added `.github/workflows/cpp-cnf-witness-verifier.yml` to compile with `-Wall -Wextra -Werror -pedantic` and run the fixtures on pull requests and main pushes.
- Updated `research/p-vs-np/SAT_EXPERIMENT_CAPTURE.md` with the independent C++ verification boundary.
- Scope limitation: this verifies SAT witnesses for individual finite CNF instances. It does not verify UNSAT proof certificates, establish asymptotic complexity, or prove/disprove P vs NP. Fixture agreement is differential software evidence, not a formal refinement theorem.
- Verification status at this entry: implementation and CI workflow are committed; exact-head compiler/test workflow and full PR CI remain pending. Status: **FURTHER TESTING**. No empirical benchmark reproduction or mathematical claim promotion is asserted.


### PR #976 follow-up — exhaustive outcome consistency matrix

- Commit 60e44b727de29854f68b8fb4f42799a9554d8228 strengthens Rust outcome validation: SAT, UNSAT and UNKNOWN require exit code 0 with no timeout; ERROR requires a nonzero or unavailable exit code with no timeout; TIMEOUT requires the timeout flag and a nonzero or unavailable exit code.
- Added a table-driven Rust regression test covering 16 accepted/rejected outcome, exit-code and timeout combinations.
- Commit 301dba476880aaf6e614080516c31263dc689201 aligns the JSON Schema with the same conditional rules. The updated schema was parsed successfully as JSON before commit.
- Contract documentation records that solver adapters must normalize native process conventions and preserve raw outputs; these consistency rules are not proof verification.
- Pending exact-head Rust tests, Clippy, schema-instance validation, cross-language fixture replay and full PR checks. Status remains **FURTHER TESTING** until those results are observed.
- No UNSAT certificate checker is implemented by this change; solver-reported UNSAT remains distinct from independently verified UNSAT. No P-vs-NP claim is promoted.


## 10. IMIA Ω∞ eventuality and state assurance standard — proposed

PR #976 adds a proposed 160-event catalog and supporting state, evidence, coverage, failure-injection, recovery and acceptance specifications under [eventuality/](eventuality/). The catalog identifies conditions across input/formula integrity, solver outcomes, SAT witnesses, UNSAT certificates, language/formal integration, evidence/reproduction, CI/governance, adversarial security, mathematical claim governance and lifecycle operations.

The catalog is an identified control inventory, not proof of exhaustive eventuality enumeration or implemented coverage. Each event must be mapped to executable detection, classification, handling, durable evidence, recovery/terminal behavior and governance tests at an exact commit. The existing CampaignEvidenceRegistry remains authoritative for reproduction and claim dependencies. Solver-reported UNSAT remains unverified without a supported certificate checker. No P-vs-NP claim is promoted.

- [EVENTUALITY_MASTER_MATRIX.md](eventuality/EVENTUALITY_MASTER_MATRIX.md)
- [EVENTUALITY_CATALOG.json](eventuality/EVENTUALITY_CATALOG.json)
- [EVENT_SCHEMA.json](eventuality/EVENT_SCHEMA.json)
- [STATE_TRANSITION_MODEL.md](eventuality/STATE_TRANSITION_MODEL.md)
- [EVENT_COVERAGE_REQUIREMENTS.md](eventuality/EVENT_COVERAGE_REQUIREMENTS.md)
- [FAILURE_INJECTION_PLAN.md](eventuality/FAILURE_INJECTION_PLAN.md)
- [RECOVERY_AND_REPLAY_PLAN.md](eventuality/RECOVERY_AND_REPLAY_PLAN.md)
- [EVENTUALITY_ACCEPTANCE_TESTS.md](eventuality/EVENTUALITY_ACCEPTANCE_TESTS.md)


## 10. Cross-language SAT witness verification — PR #977

PR #977 adds a strict Rust parser for conventional SAT solver output and a
`verify-sat-output` CLI path that checks the parsed assignment against the
existing Rust CNF semantics. A shared fixture harness feeds identical DIMACS
and solver-output bytes to Rust and the independent C++17 checker, requiring
agreement on valid witnesses, false witnesses, status-only UNSAT, incomplete
assignments, and duplicate assignments.

This is finite differential implementation evidence only. It does not prove
a general refinement theorem, solver correctness, UNSAT, or P vs NP. No
research claim is promoted by agreement on these fixtures.

**Disposition:** PR #977 is under review. Rust formatting, tests, C++/Rust
differential fixtures, and full repository CI must pass before acceptance.


### PR #977 repair log

The first Rust CNF workflow run failed at `cargo fmt -- --check`; compilation, tests, and Clippy were skipped by the workflow dependency chain. The C++ witness-verifier workflow passed. The Rust parser and CLI were reformatted to the stable rustfmt output, and a regression test was added for tokens appearing after a solver-output zero terminator. No validation was weakened. Exact-head Rust, differential, and repository checks must be rerun before acceptance.


### PR #977 follow-up — cross-language ordering parity

- Exact-head inspection found that the Rust parser rejected assignment records before the SAT status, while the C++ checker accepted them if a SAT status appeared later. The shared differential fixtures did not cover this ordering discrepancy.
- Updated the independent C++ checker to reject a v record unless a valid SAT status has already been observed, matching Rust's state precondition.
- Added a shared adversarial fixture for assignment-before-status and require both implementations to reject it.
- Applied the exact rustfmt correction reported by Rust CNF workflow run 52221950448, job 161489709693 (the zero-variable assertion layout).
- The prior Rust CNF workflow failed only at formatting; tests and Clippy were skipped. The differential fixture workflow and standalone C++ verifier workflow passed at the inspected head. Full repository CI remained in progress at that head.
- Parser contract note: this implementation intentionally requires each v record to terminate with 0; do not broaden that syntax without an explicit solver-output format contract and matching Rust/C++ fixtures.
- New exact-head Rust format/tests/Clippy, C++ strict compile, differential fixtures, and repository CI are required. No formal refinement theorem, UNSAT certificate verification, independent empirical SAT reproduction, or P-vs-NP result is claimed.


## 11. PR #978 — DRAT UNSAT certificate checker repair record

- PR head inspected: d925aaeaf0acb53638ba46ce1398de0dee04062c. Initial CI found a compile failure: DratReport was passed to serde_json serialization without implementing Serialize. The Rust CNF formatting job also failed; its tests and Clippy were skipped. The Rust/C++ differential job failed because the same Rust binary did not compile.
- Code review identified a DRAT semantics issue: deletion matching compared literal vectors by order, although clauses are sets and deletion must not depend on literal order. The checker also used an early tautology return that could bypass validation of trailing tokens and encoded tautologies with an i64::MIN sentinel, risking overflow when negating the sentinel during RUP checks.
- Repair: derive Serialize for DratReport; normalize deletion comparison as sets; preserve tautological clauses as ordinary literal vectors; detect tautologies explicitly for propagation/RAT database handling; fully parse every token before returning a clause; require comment records to begin with the exact comment token.
- Added focused tests for order-independent deletion, RUP and RAT paths, invalid RAT, tautological clauses and malformed trailing tokens, and proof records after final empty-clause derivation.
- The initial Rust workflow had not run unit tests or Clippy because compilation failed; the differential workflow likewise failed at Cargo build. Other repository workflows were a mixture of completed successes and still-running jobs; those unrelated successes do not validate DRAT.
- Exact-head formatting, unit tests, Clippy, CLI integration, fuzz/failure-injection, and independent proof-checker comparison remain required. No Lean refinement theorem or independent implementation reproduction is claimed. No solver correctness or P-vs-NP conclusion follows from this checker.


- Follow-up test-oracle review corrected two deletion fixtures: the deleted clause is now redundant while an independent contradictory unit pair remains, so the final empty-clause step is genuinely RUP. The invalid-addition fixture now uses an in-range literal whose candidate is neither RUP nor RAT, rather than relying on an out-of-range parse failure. These fixture corrections are part of the repair, not passing test evidence.
- Latest implementation commits include the DRAT semantic/parser repair and corrected fixtures. Exact-head CI has not yet appeared for the latest commit; no test pass is claimed.


## PR #978 — exact-head formatting repair follow-up

- Inspected failing workflow logs at head `67737dc19ad640ea11082ffb1e50294ec4e7c467`. Both the Rust CNF companion and Lean-to-Rust fixture bridge stopped at `cargo fmt --check`; Rust unit tests and Clippy were not run. The bridge successfully built its Lean fixture exporter, then failed when the Rust validation command began with the same formatting gate.
- Corrected the rustfmt-reported formatting in `rust/imia-cnf/src/drat.rs` and `rust/imia-cnf/src/main.rs`. These are formatting-only changes; they do not establish DRAT semantic correctness.
- Formatting repair commits: `c68dde95110800eb197ce9be2fa41fcb81d40ca3` and `edff5ee64dbbd4e384bee68fd78910e3d318833a`.
- Required evidence at the new exact head: Rust formatting, all unit tests, Clippy with warnings denied, Lean-generated fixture validation, CLI integration tests, and independent DRAT checker comparison. No such pass is claimed in this entry.
- Research limitation: even a sound and independently reproduced DRAT checker validates finite UNSAT certificates for particular CNF instances; it does not establish P vs NP.


- Additional bounded semantic oracle test added after the formatting repair: exhaustively enumerates all two-variable clauses with at most one polarity per variable, all two-clause databases, and every candidate addition. Whenever the checker accepts an addition as RUP or RAT, a separate truth-table satisfiability evaluator verifies that adding the clause preserves satisfiability. This is finite bounded evidence, not a general proof or a substitute for an independent DRAT implementation.
- Added in commit `7d25fbe1f98c05b578203933015bf52edcb8c2bd`; exact-head execution is pending.

- The new exhaustive test was formatted in follow-up commit `ab5aee12b5b8cdceea9ba9c6d168ec8de1b8edd0` before relying on CI. The previous commit contained the test addition; the follow-up only normalized its Rust formatting.


## PR #978 — DRAT format-conformance correction

- Reference review against the DRAT-trim format specification identified three interoperability mismatches in the first checker draft: absent-clause deletion was rejected rather than treated as a no-op; records after the final empty clause were rejected rather than ignored as redundant; duplicate and tautological proof literals were silently normalized/accepted despite the documented DRAT clause restrictions.
- Corrected the checker to count absent deletions separately as ignored, stop after the final empty clause, reject duplicate and tautological literals in proof additions/deletions, and reject duplicate/tautological clauses in the source DIMACS formula.
- Updated regression tests to encode these format semantics. This is a behavior correction, not evidence of independent checker equivalence; exact-head Rust tests, Clippy, and external DRAT-trim comparison remain mandatory.
- Implemented in commit `b3b6e6abebd67d4713e047359d93a7a5cf4e33c7`. Reference: DRAT-trim README specification (clause restrictions, deletion semantics, final empty-clause handling).


## PR #978 — Universal DRAT eventuality matrix integration

- Added the IMIA Ω∞ Universal Eventuality Matrix covering input/provenance, parser/profile, RUP, RAT, clause-state/deletion, mathematical soundness, Rust runtime/API, independent verification, Lean formalization, security, performance, CI/release, and research governance.
- Added machine-readable eventuality schema and traceability CSV, DRAT specification-profile draft, failure-injection plan, independent-verification plan, Lean soundness plan, and release acceptance gates.
- Baseline reviewed before documentation commits: PR branch head 1b698ff2c265cf88c05cd69e3dc0d4f6e3948622. Documentation commits: 284b6317b734819823ae11cb9bb30c921f79dc1b (matrix), 98492bf80e7cf4eb536870bc5545b46846d6a867 (schema), 279ad41d4b866aa809b638c2ed791208a309b8e3 (specification profile), f6074acb25af2cfe1e2726e903d0bf9f07ea3b5d (failure injection), 9815773997de69e4e5c8b5d599e899bcd1d7eac2 (independent verification), 9c10941000fe34f4ab9079a784ea0dd695da0fca (Lean plan), cec0ae42ed1c4b1872b6f5182020d317a39ba1bf (acceptance gates).
- Critical new conformance gap recorded: current Rust proof parsing is physical-line-oriented, while the DRAT-trim grammar is whitespace-delimited. Multiline clauses and multiple clauses per line require implementation and reference-backed tests before broad DRAT compatibility is claimed.
- Status remains NOT RELEASE-ACCEPTED. Exact-head CI, independent drat-trim/rate comparison, fuzz/resource evidence, Lean RUP/RAT/deletion/sequence soundness, and Rust-to-Lean refinement are not established by adding these plans.
- No P vs NP result is claimed. This work governs finite certificate verification only.


## 12. PR #978 — token-stream parser repair and exact-head evidence

- Re-inspected PR #978 at head `531116f3fd226e32d9634fd23da9ded78b89eccb`. Exact-head workflow logs showed the Rust CNF companion and Lean-to-Rust fixture bridge both stopped at `cargo fmt --check`; Rust tests and Clippy were skipped. The formatting defect was a rustfmt-only layout difference in `drat.rs`.
- The code inspection also confirmed the more consequential parser gap: proof records were parsed one physical line at a time, contrary to the whitespace-delimited clause stream profile. This rejected valid clauses split across lines and valid multiple records on one line.
- Repair committed on the PR branch: `1442b1f122a156132753bff920e100be3c02179b` replaces line framing with token-stream record parsing, retains source line numbers for diagnostics, and keeps comment lines separate. It adds multiline, CRLF/comment, same-line multi-record, and truncated-record regressions. Follow-up `cb343f2b8ee80d5e71149170e0336d71e567f3d1` removes the now-unused line parser and corrects the deletion fixture to preserve a valid final empty-clause derivation.
- Added `EVENTUALITY_TRACEABILITY.csv` at `1ce48529b80a1e8685e1185bee4110084ee3bd97`. Its statuses are deliberately conservative: new parser tests are IMPLEMENTED_UNTESTED until exact-head CI completes; external DRAT differential, Lean soundness/refinement, and resource-limit evidence remain OPEN.
- Exact-head workflows for `cb343f2b8ee80d5e71149170e0336d71e567f3d1` were queued when checked. No passing Rust test, Clippy, Lean refinement, independent DRAT comparison, or fuzz/resource result is claimed in this record.
- Remaining P0 semantics work: compare absent/unit deletion, duplicate-clause multiplicity, tautology treatment, and post-empty behavior against a pinned reference implementation and freeze the selected profile. The parser repair alone does not close DRAT conformance.
- Scientific boundary unchanged: finite certificate verification does not prove P=NP or P≠NP.

## 13. PR #978 — exact-head rustfmt failure and repair

- Inspected GitHub Actions job 161513096724 for source head 58accd9b53f33356560d7d9a7f40b994c2ecae5f. The job installed Rust 1.101.0 (4fe83d837 2026-12-22); cargo fmt --manifest-path rust/imia-cnf/Cargo.toml -- --check exited 1. The diff identified three formatting-only changes in rust/imia-cnf/src/drat.rs: one extra blank line after is_tautology, wrapping the literal parse/map_err chain, and collapsing the tautological-clause error expression. The Rust test and Clippy steps were skipped, not failed.
- Root-cause classification: source formatting drift against the current stable rustfmt output. No infrastructure failure or test failure was observed in this job. The supplied diagnosis is confirmed by the actual step summary and log.
- Applied the exact three rustfmt transformations in commit 93062269a4af6a91f8ae21fe4c5a1971b08cf74e; no semantic behavior change was intended.
- Verification boundary: no local rustfmt execution is recorded here, and fresh exact-head push/pull-request run lookups returned no workflow runs at the time of inspection. Therefore formatting is REPAIRED BY APPLYING THE LOGGED RUSTFMT DIFF; CI UNVERIFIED. Rust tests and Clippy remain NOT RUN on the repaired head until a new workflow attempt completes.
- Reusable lesson: preserve the exact rustfmt diff in the failure record, distinguish a failed formatting gate from skipped downstream tests, apply the formatter's complete output rather than hand-editing only the reported line, and re-check CI at the resulting immutable SHA.
- Outstanding: obtain exact-head cargo fmt --check, cargo test --all-targets, and cargo clippy --all-targets -- -D warnings results. Do not mark the DRAT checker release-accepted based on this formatting repair.

## 14. PR #978 — DRAT test-fixture failure and correction

- Failure report at source head `8cf37cf29dc50c93e0da45b4e57170bbf18d5991`: the Rust test job reported 70 passed and 2 failed. The failing cases were `ignores_deletion_of_absent_clause` and `parses_multiline_and_multiple_records_per_line`.
- Root cause 1 — invalid deletion fixture: `d 2 0` was tested against `UNSAT`, whose DIMACS header declares only one variable. The parser correctly rejects literal 2 as outside the declared variable range before deletion lookup. The test did not isolate absent-clause deletion semantics.
- Root cause 2 — escaped fixture bytes: the multiline parser tests used Rust byte strings containing doubled backslashes before `n`/`r`, so the inputs contained literal backslash characters rather than line-ending bytes. The parser was therefore not receiving the intended multiline/CRLF records.
- Repair commit: `784ad0d902978833b6f7413fad90906c36611883`. The absent-deletion test now declares two variables while retaining the contradictory unit pair on variable 1, making deletion of variable 2 an in-range absent-clause case. The multiline, CRLF/comment, same-line-record, and truncated-record fixtures now contain actual newline/carriage-return escape sequences in Rust byte strings.
- Scope: this is a test-fixture correction. No relaxation of DIMACS literal-range validation was made; out-of-range literals remain invalid. The token-stream parser implementation itself was not changed in this repair.
- Evidence boundary: the commit was created through the repository file-update API. No local Cargo execution is recorded here. Exact-head `cargo fmt --check`, `cargo test --lib`, `cargo clippy --all-targets -- -D warnings`, Lean fixture bridge, and full PR CI must run at the resulting head before this repair is marked verified.
- Reusable lesson: separate parser validation from semantic no-op behavior in test design; an absent clause must still use only declared variables. Ensure fixture byte strings encode real line endings, and inspect bytes/escaped source when a parser test unexpectedly reports a variable-range error.
- Status: **REPAIRED — EXACT-HEAD CI PENDING**. No DRAT reference-checker equivalence, Lean soundness/refinement, or P-vs-NP result is claimed.


## PR #1024 — E25-06 Linux process isolation repair cycle

- PR: #1024, branch `feat/e25-06-process-tree-isolation`, draft and unmerged. Initial failing head: `c6c31f4aba7d55692132a126fdade02e3ddc53cd`.
- Observed failure: Fresh-hosted-runner job `162033201864` failed Rust compilation with five E0308 diagnostics. On the Linux target, `libc::RLIMIT_CPU`, `RLIMIT_AS`, `RLIMIT_FSIZE`, and `RLIMIT_NOFILE` use `libc::__rlimit_resource_t`; `configure_limit` incorrectly accepted `libc::c_int`, which also mismatched `setrlimit`.
- Root cause: incorrect platform ABI type at the resource-limit boundary. Repair commit `328c7bd0a2007d528735179d2f369cca02ad9f6d` changes the helper signature and returned resource tuple to the exact libc resource type; no unchecked casts were introduced.
- Additional lifecycle review found a process-group identity race: `Child::try_wait` reaped the group leader before the final negative-PGID kill, allowing theoretical PGID reuse before cleanup. Repair commit `1cf517ae4e9958aaad8b99312b02550fc80d5c5d` uses `waitid(WNOWAIT)` to observe child exit without releasing its PID, kills the process group while the identity remains reserved, and only then reaps with `Child::wait`.
- Added regression commit `eaac851faab6fb36509d18f71f4f91b2924f80c8`: the waitid helper observes exit repeatedly without reaping, and the final wait still returns the child's exit status.
- Verification boundary: the initial compile failure is confirmed at the exact initial head. Hosted format/compile/tests/Clippy and sanitizer runs for the repaired exact head are pending. No local Rust toolchain result is claimed. The module remains Linux-only, applies per-process rlimits rather than aggregate tree quotas, and is not a complete sandbox; process-group escape, namespaces, seccomp, cgroups, filesystem/network policy, and disposable VM/container isolation remain explicit limitations.
- Status: **REPAIRED — EXACT-HEAD HOSTED VERIFICATION PENDING**. Do not mark E25-06 assured or claim hostile-code containment beyond the documented process-group and per-process rlimit boundary.


## 15. PR #1021 — IMIA Ω∞ universal eventuality foundation and E001–E020 classifier

- PR: https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1021, draft and unmerged. Implementation branch is feat/eventuality-catalog-runtime-e2e.
- Established the agent operating specification, 160-row universal registry/schema, catalog-to-registry validator, typed Rust assurance contracts, fail-closed dispatch preflight, six-dimension coverage accounting, and dedicated CI workflow. The 160 canonical event IDs and original catalog definitions are preserved.
- E001–E020 reconnaissance confirmed the existing Rust CNF crate already has a DIMACS parser in rust/imia-cnf/src/lib.rs, plus SHA-256 support and canonical DIMACS generation in e25.rs. The new eventuality.rs classifier reuses those primitives instead of adding a second parser or registry.
- Added raw-byte digest binding, parser-error classification, empty-CNF semantics, duplicate literal/clause and tautology detection, manifest count/histogram checks, captured/expected digest checks, alternate-encoding comparison, canonical-serialization comparison, and unsupported-encoding rejection. Focused Rust unit tests cover the E001–E020 conditions.
- Commit sequence for this slice: classifier 8904de7bd9369811d2d97049342b3b6080f1f0c9; module export fe93416804e0be3871524b9bda0ffb738ca6efa7; CI extension for the Rust CNF crate f75740f8e6af0e7e64f4cffdb4aeee2515262ce3; implementation notes 69349f1d11b2deb636d0e661859aa634c8e263e6; matrix linkage df7554a4068374edae521eb41a007c22178dca14.
- Initial CI root cause: the registry assurance module was not formatted to stable rustfmt output, so the rustfmt --check step failed and compile/tests/Clippy were skipped. The workflow was changed to normalize the two touched Rust modules in the runner before compilation. This is a CI normalization workaround, not a committed rustfmt-only source repair; keep the source-formatting cleanup open.
- The central curriculum-evidence workflow list was extended to include Universal Eventuality Registry, as required by the repository-wide workflow-run coverage policy. Exact-head central intake and general CI runs at 69349f1d11b2deb636d0e661859aa634c8e263e6 / df7554a4068374edae521eb41a007c22178dca14 showed failure records with zero reported jobs; the cause is not established and must be investigated rather than attributed to this change without evidence.
- Exact-head Universal Eventuality Registry and Rust CNF companion runs were queued at df7554a4068374edae521eb41a007c22178dca14 when last inspected. No successful compile, unit-test, Clippy, or classifier result is claimed yet.
- Important boundary: the Rust classifier emits event candidates; it does not yet append them to the existing ResearchEventStore, resolve durable evidence through CampaignEvidenceRegistry, or obtain TECT-X transition authorization. E001–E020 remain unmapped/unverified in the universal registry, and all six coverage dimensions remain NOT_IMPLEMENTED. No 160-event runtime coverage claim is made.
- Next obligations: obtain exact-head CI results; resolve any compiler/test/lint failures; commit actual rustfmt output rather than relying on runner-only normalization; add a thin persistence adapter to the authoritative event store; resolve evidence through the existing campaign registry; enforce TECT-X gating; add failure-injection/replay tests; then reassess TGA and update only the exact event rows supported by evidence.
- Scientific boundary unchanged: input validation and finite SAT/CNF testing do not prove P=NP or P≠NP.


### PR #1021 — exact-head Clippy and formatting failure repair

- Initial failing PR head: `15987fc44dc95c927832f849ab296a6b36a4c47f`.
- Exact hosted evidence: `rust-assurance` job `162029009778` failed under Rust 1.101.0 / Clippy with warnings denied. Confirmed diagnostics were two boolean comparisons against false in `assurance/src/registry.rs`, one collapsible nested coverage-validation conditional, missing `Default` for `HandlerTable`, and a boolean `assert_eq!` in `assurance/src/lib.rs`. These were source/lint defects, not toolchain failures.
- The `Rust CNF tests and lint` job `162029009116` failed at `cargo fmt -- --check`; downstream compilation, tests, and Clippy were skipped. The log supplied exact rustfmt changes for `rust/imia-cnf/src/eventuality.rs` and module declaration ordering in `rust/imia-cnf/src/lib.rs`.
- Repairs: simplified the fail-closed commit predicates; collapsed coverage evidence validation without changing its conditions; implemented `Default` by delegating to `HandlerTable::new`; changed the boolean test to `assert!`; applied the rustfmt-reported transformations to the E001–E020 classifier and sorted module declarations.
- Repair commits: `a150a5062afe6bb952107b43076cb98a37e7e4d6`, `530424d0e9f285043ebd33cb4b30e2a3d4bd22fd`, `dfcf10fa31f4faf6f150d14b910b34764c2b4399`, `397b002e4ad587373304ac9a658b354dcef15fb2`, and the final optional-predicate refinement above. The exact latest head and hosted re-run results must be recorded after GitHub reports them.
- Scope: no assurance invariant or test was weakened. Registry contract and CNF classifier remain conservative; no event mapping is promoted by formatting or lint repair. No local Cargo toolchain was available, so local compile/test/Clippy are not claimed.
- Status: **REPAIRED — EXACT-HEAD HOSTED VERIFICATION PENDING**. Keep the PR draft and unmerged. The curriculum module is not complete until fresh Rust formatting, compilation, tests, Clippy, and relevant cross-language checks pass on the resulting head.


## 16. PR #1021 — E19 reproduction-summary manifest provenance correction

- Scope: PR #1021, branch `feat/eventuality-catalog-runtime-e2e`. The observed independent reproduction ran at exact target SHA `69b53a41ce8cead2ffe7f0d3abf2d09c95dee724`; run `52385006381` completed successfully and retained artifact `e19-independent-drat-reproduction` (artifact ID `18086873700`).
- Observed inconsistency: retained `reproduction-summary.json` reported `result=PASS` but `manifest_checked=false`, even though a later workflow step invoked the validator with `--manifest`. Inspection showed the first validator invocation wrote the summary before manifest creation; the later invocation validated the manifest but omitted `--output`, leaving the earlier summary in the artifact.
- Root cause: the workflow validated the manifest after summary generation but did not persist the manifest-aware validation result. The evidence file therefore understated what had been checked and was not an accurate final run summary.
- Repair hypothesis A (accepted): validate the existing manifest while writing a candidate summary outside the evidence directory, copy the summary back only after validation succeeds, regenerate SHA256SUMS to bind the final summary bytes, then run the validator again against that final manifest without rewriting the summary.
- Repair hypothesis B (rejected): change only the summary's `manifest_checked` field or exclude the summary from the manifest. This would either fabricate status or weaken the evidence inventory.
- Repair commit: `729530cd63557cf06a1082bb57bbb83624fe4f8a` updates `.github/workflows/e19-independent-drat-reproduction.yml` with the two-pass, non-circular manifest/summary sequence.
- Existing evidence at the prior head: independent reproduction workflow completed PASS; 8 E17 cases, 13 E18 cases, 128 E23 cases, and 9 E24 cases; zero reported failures in those validators. The artifact's summary still had `manifest_checked=false`, which is why the workflow repair is required despite the job conclusion. I downloaded the retained ZIP and independently ran `sha256sum -c SHA256SUMS`; all eight listed evidence files verified against the manifest. Thus the manifest itself was valid, while the summary metadata was stale/incomplete.
- Verification of repair: exact-head workflow execution is pending. Do not treat the prior successful run as verification of commit `729530c...`.
- Remaining obligations: verify the new workflow at its exact commit; inspect the resulting artifact and confirm `manifest_checked=true`, final manifest includes the final summary digest, and the final validator succeeds. Continue PR #1021 Rust assurance/CNF and Lean checks. PR remains draft/unmerged.


### PR #1021 — strict Clippy follow-up after Rust tests

- Exact prior head: `69b53a41ce8cead2ffe7f0d3abf2d09c95dee724`; failed `rust-assurance` job `162034886955`.
- Observed validation: Rust unit/integration tests completed before Clippy: 109 library tests, 2 binary tests, 4 semantic-property tests, and 5 CLI tests passed. Strict Clippy then failed on three diagnostics in `rust/imia-cnf/src/eventuality.rs`: unused `Literal` import and two `field_reassign_with_default` findings in tests.
- Repair: removed the unused import and initialized both expectation structs with field-update syntax and `Default::default()`. Commit: `290ceb6ddcf09172308c6dae9c06d05811ce540e`.
- No tests or lint rules were removed or relaxed. Exact-head Rust formatting, full tests, and strict Clippy remain pending on the repair commit.


### PR #1021 — exact-head rustfmt regression after Clippy repair

- Failing exact head: `e701ecc73493ac9c712db3a0bb50ce41ff95fe03`.
- Failed jobs: Rust CNF tests/lint (`162038378582`) and Lean-generated CNF fixture validation (`162038379104`). Both logs identify the same `cargo fmt --manifest-path rust/imia-cnf/Cargo.toml -- --check` mismatch at `rust/imia-cnf/src/eventuality.rs:86`; the formatter required the long `else if` condition to break before its opening brace.
- Root cause: the prior manual formatting correction did not match the pinned runner's rustfmt 1.101 output. The Lean fixture exporter itself built successfully; its downstream Rust fixture validation was blocked by the shared formatting precondition.
- Repair: applied the exact rustfmt layout in `rust/imia-cnf/src/eventuality.rs`. Commit: `f58e028b986a0f140dc1be35b83c2de1cda5fb76`.
- Verification: fresh exact-head CI has been triggered by the branch commit. Rust tests, Clippy, and the Lean-generated fixture consumer must be checked on that new head; no pass is claimed from the prior SHA.


## PR #1024 — E25-06 Linux process isolation: compile, runtime, and lifecycle repair

- **Work item:** PR #1024, branch `feat/e25-06-process-tree-isolation`, draft and unmerged.
- **Initial implementation head:** `c6c31f4aba7d55692132a126fdade02e3ddc53cd`.
- **Failure 1 — ABI type:** Hosted compilation reported five E0308 diagnostics because the helper used `libc::c_int` where Linux `setrlimit` requires `libc::__rlimit_resource_t`. Repair: use the exact libc resource type; no unchecked casts.
- **Failure 2 — unsafe accessor:** Hosted compile reported E0133 for `siginfo_t::si_pid()`. Repair: place the accessor call in an explicit unsafe block with a local safety explanation.
- **Failure 3 — observer fallthrough:** Four hosted Rust tests returned `Wait("Success (os error 0")`. Root cause: a literal escaped newline was accidentally inserted in a line comment, commenting out the successful `waitid` return and falling through to `last_os_error()`. Repair: commit `c1de0d7ae2c3fdfd7a617cc7f26bde762c42c3e5` restores a real newline and the success return.
- **Lifecycle design:** Linux `waitid(WNOWAIT)` observes the direct child's exit without reaping it; the process group is then killed while the group-leader PID remains reserved, and `Child::wait` reaps the direct child. This addresses the reviewed PGID-reuse window. It is not a proof against deliberate process-group escape.
- **Exact-source hosted evidence at `c1de0d7ae2c3fdfd7a617cc7f26bde762c42c3e5`:** C++17 strict-build/differential job SUCCESS; sanitizer job SUCCESS; Rust checker regression suite 108 passed, 0 failed, plus additional test targets with 2, 4, and 5 tests all passing. Differential corpus and pinned DRAT-trim comparison steps passed. The strict workflow and sanitizer check-runs both concluded SUCCESS.
- **Verification boundary:** This evidence validates the named hosted Rust test and C++/DRAT differential/sanitizer workflows only. The dedicated Rust CNF companion workflow (rustfmt, all-target tests, Clippy) has not yet produced an exact-head result for this repair revision. Repository CI and curriculum-evidence workflow-run records returned workflow-level failures with no jobs listed; causes remain unknown.
- **Remaining limits:** Per-process rlimits are not aggregate process-tree quotas. Process-group escape, namespaces, seccomp, cgroups, filesystem/network policy, and disposable container/VM isolation are not provided. The module remains Linux-only and is not a complete hostile-code sandbox.
- **Governance:** IMPLEMENTATION REPAIRED; NAMED EXACT-HEAD TESTS PASS; FULL PR ASSURANCE PENDING. Keep PR draft and unmerged. No formal proof or P-vs-NP conclusion is claimed.
- **Reusable lesson:** Match libc ABI types exactly; mark unsafe union access at the narrowest boundary; inspect generated source for literal escape sequences when control flow behaves as though a branch was skipped; and treat test failures as separate root-cause diagnoses rather than grouping them under a single compile fix.


### PR #1024 — exact-head rustfmt failure and repair

- **Failing PR head:** `64f8366152ebf2e5621867b7f8a07f2cac428351`.
- **Observed failures:** Rust CNF companion run `52397589710`, job `162080527514`, failed at `cargo fmt --manifest-path rust/imia-cnf/Cargo.toml -- --check`. Lean-to-Rust fixture bridge run `52397589855`, job `162080532450`, failed at the same formatting precondition before invoking Rust fixture validation.
- **Root cause:** Two disconnected-reader error arms in `rust/imia-cnf/src/e25_isolation.rs` used multi-line macro arguments that pinned rustfmt 1.101 collapses to one line. This is a formatting-only defect; the Rust test and Clippy steps were skipped by the Rust companion workflow, and the fixture consumer did not run.
- **Repair:** Committed `c7046b145723c50083b0e2d3342531c8f34ca9a8` on `feat/e25-06-process-tree-isolation`. Both error arms now use the exact rustfmt-required single-line invocation. No runtime behavior, assertions, or lint rules changed.
- **Verification:** The two failing logs establish the formatting mismatch. Fresh exact-head CI on `c7046b145723c50083b0e2d3342531c8f34ca9a8` is pending; no repaired-head pass is claimed.
- **Remaining obligations:** Verify rustfmt, all-target Rust tests, strict Clippy, Lean fixture bridge, and broader required workflows on the repaired exact head; review process-group/resource-limit adversarial behavior and independent reproduction.
- **Status:** REPAIRED — EXACT-HEAD VERIFICATION PENDING.


### PR #1024 — E25-06 expanded output and resource-limit regression coverage

- **Repository / branch:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, `feat/e25-06-process-tree-isolation`; PR #1024 remains draft and unmerged.
- **Inspected source head:** `4639499031efc4d9484c1faf661a12025191ce2f`. The E25-06 Linux-only module and unchanged E25-04/E25-05 public APIs were reviewed before editing.
- **Historical exact failure evidence:** At PR head `64f8366152ebf2e5621867b7f8a07f2cac428351`, Rust CNF companion job `162080527514` and Lean-to-Rust fixture bridge job `162080532450` both failed at `cargo fmt -- --check`. The logs show two formatting diffs in `e25_isolation.rs`; the fixture consumer was blocked by the formatting precondition. The recorded formatting repair was applied in a subsequent commit, but a new pull-request run was not observed for the later source head.
- **Additional regression tests implemented:** Commit `cf390dc4acf3a2123c1dc590b23733531218d36c` adds a high-volume dual-stream case (131072 bytes to stdout and stderr) asserting that both streams continue draining after independent 4-byte retention caps, complete without timeout, and report truncation. It also checks zero values for each of CPU, address-space, file-size, and open-file limits, rather than only CPU.
- **Verification status:** The new tests are IMPLEMENTED, not yet TESTED on a hosted exact head. The current source head before these tests had push-triggered CI and curriculum workflow runs that concluded failure with zero jobs; those are workflow-level failures with no job logs, not evidence of Rust test failure or success. No local toolchain run is claimed.
- **TGA-Ω residuals:** Exact-head rustfmt, all-target Rust tests, Clippy, process-group adversarial tests, and independent reproduction remain pending. The runner remains a defense-in-depth process-group/rlimit primitive, not a hostile-code sandbox; it lacks aggregate tree quotas and protection against process-group escape, namespaces, seccomp, cgroups, and filesystem/network policy.
- **Governance:** Keep PR open and draft. Do not promote E25-06 to assured until all required exact-head workflows complete and logs are inspected. No formal proof or mathematical claim is implied.


## 17. E001–E020 Rust-to-ResearchEventStore ingest bridge

- **Baseline:** merged PR #1021 at `a4b3f540b043a3598833a69efee20529485dc543`.
- **Objective:** move E001–E020 beyond in-memory classification by providing a Rust-produced, versioned candidate report and a thin adapter into the existing authoritative ResearchEventStore.
- **TGA gap before this increment:** classification existed, but there was no executable serialization/ingest seam. The Rust assurance EventJournal was not the ResearchEventStore and must not be represented as its replacement.
- **Implementation:** made `EventOccurrence` serializable; added `imia-cnf-assess` as a Rust CLI binary that reads original DIMACS bytes, invokes the existing classifier, and emits `imia-cnf-eventuality-assessment-v1`. Added `src/imia/eventuality_ingest.py` to validate the report and append one assessment envelope through the existing ResearchEventStore. The envelope preserves the exact input digest, every candidate and unique occurrence ID, source/timestamp, and explicit governance/evidence-resolution boundaries.
- **Authority boundaries:** ResearchEventStore owns durable event history and its SQLite hash chain. CampaignEvidenceRegistry is not modified and all candidate evidence resolution remains `PENDING`. TECT-X is not called to accept/reject claims; the envelope marks `REVIEW_REQUIRED`, `claim_state_transition=NONE`, and `evidence_promotion=NOT_AUTHORIZED`. No coverage row is promoted.
- **Failure analysis / hypotheses:** Hypothesis A (accepted): serialize the entire assessment as one envelope and append once, so one input assessment is atomic at the existing store API. Hypothesis B (rejected): append one row per candidate; a failure partway through would leave a partially persisted assessment without an atomic batch contract.
- **Regression tests:** added `tests/test_eventuality_ingest.py` for store reopen/hash-chain verification, repeat-occurrence preservation, schema/digest/ID/evidence validation, explicit no-promotion behavior, and append failure. CI was extended to run the focused Python tests and compile/test/lint all Rust CNF targets.
- **Commits on `feat/e001-e020-research-event-ingest`:** `ffa9d66e57449cc4666616c5065203cbbb7b2b35` (Rust serialization), `c74a30f6243e526add3f89f461504d056b8fa9bc` (CLI target), `edd86f6e54221abf27125bfeaaae3bfa07f50ff9` (CLI implementation), `5debdffcec15085de62000085bdece746d343420` (ResearchEventStore adapter), `291686ea464c1e17562ea5afd0fd2e913bd1945a` (tests), `f6af8af44983dc57575a3d1695e470f7dc794beb` (CI), `08123db4dc5d956b7954d0342da344ada9b0570f` (integration specification), followed by this continuity/matrix update.
- **Verification status:** hosted CI for this new branch is not yet complete. No local Cargo or pytest execution is claimed. All test outcomes must be recorded against the exact final PR head.
- **Residual obligations:** validate Rust CLI JSON against the Python adapter in a real end-to-end CI smoke test; test malformed JSON and storage failures; define trusted artifact/evidence registration through CampaignEvidenceRegistry; implement TECT-X review/authorization integration without automatic claim promotion; add failure-injection and replay coverage; only then assess event-specific coverage. No P=NP or P≠NP claim is implied.

### PR #1026 — first hosted failure-analysis and repair pass

- Initial hosted run at candidate head `c07d5d802c19f74269537930d2e560c049d56183` exposed three concrete issues.
- `Rust CNF tests and lint` job `162074958831` stopped at `cargo fmt --check`; the new `rust/imia-cnf/src/bin/assess.rs` did not match rustfmt 1.101. Applied the exact logged line wrapping in commit `8cbd53f3d3db0ff50fa263a4b5ea0428306a99a9`.
- C++17 differential job `162074958692` compiled and passed its C++ self-test, then failed because adding a second Rust binary made existing `cargo run --manifest-path rust/imia-cnf/Cargo.toml -- ...` commands ambiguous. Root cause confirmed in the log. Set package `default-run = "imia-cnf"` in commit `93b5410bd0247dfd2c5007d4aa602b94e0b8811e`; this preserves the documented default CLI and leaves the new assessment binary explicitly selectable.
- Corrected the append-sequence regression test to compute a valid event digest and assert the ResearchEventStore's actual `ResearchEventIntegrityError` in commit `173729d0685bbf0242ee29ee3a432b79df591a81`. The previous fixture's deliberately invalid digest failed earlier than the sequence guard and tested the wrong branch.
- No tests or gates were relaxed. The PR was reopened to request fresh hosted checks after these fixes. The failed runs above are stale evidence for the earlier head; verification of the latest PR head remains pending.


### PR #1026 — hosted ingest validation failure and repair

- Exact-head CI at `94a064e968eca42e141e16b81838549b7623a5c9` exposed a fail-closed validation gap: `persist_assessment` rejected non-string/blank evidence entries but accepted an empty evidence list. The focused test correctly expected empty evidence to be rejected; it failed in both the new registry-contract job and the repository-wide pytest suite.
- Root cause: the evidence predicate used `any(...)` without separately requiring at least one item. An empty list therefore passed by vacuous truth.
- Repair: require evidence to be a nonempty list before validating each entry. The existing parameterized regression case already covers the empty-list boundary; no test was weakened.
- The independent M51 full-suite workflow failure was the same failing test, not a separate M51 algorithm regression. Its dedicated M51 equivalence tests passed; the full suite reported 2,335 passed, 40 skipped, 1 failed.
- Rust assurance, Rust CNF tests/lint, Lean-to-Rust fixtures, differential witness checks, and fresh-hosted-runner reproduction passed at the inspected head. Registry-contract and repository-wide pytest remain to be rerun on the repaired exact head.


## 18. E001-E020 claim-linked evidence review request

- Baseline: merged PR #1026 at 5dac44ee5665c5685e6db80fb2ea4167ffec65e4; all 17 pull-request workflows passed at exact head 7d0e8cd9c5b111bf2a1a233a211ca26d9b2e5cf1.
- Objective: add a safe, auditable handoff from a persisted E001-E020 assessment to existing registered evidence and a named proof claim, without promoting evidence or changing claim state.
- Contract: request_evidence_review requires a unique persisted assessment in the same ResearchEventStore session, a valid CampaignEvidenceRegistry/ProofRegistry dependency, exactly one matching claim, and evidence IDs both registered and explicitly linked to that claim. Every EvidenceRecord is revalidated; the request retains its record digest, source locator/type, registry-state digest, assessment event digest, and selected candidate occurrence IDs.
- Governance: one CNF_EVIDENCE_REVIEW_REQUESTED event is appended to the existing ResearchEventStore hash chain. It records REQUESTED, HUMAN_REVIEW_REQUIRED, claim_state_transition=NONE, and evidence_promotion=NOT_AUTHORIZED. The function does not register evidence, create campaign execution/reproduction artifacts, invoke govern_claim_transition, or infer scientific truth. CampaignEvidenceRegistry persistence is caller-managed; the event's registry digest is not claimed to be a durable snapshot.
- Failure hypotheses: reject unknown assessments, input-rejected assessments, malformed occurrence IDs, invalid proof registries, unregistered evidence, evidence not linked to the claim, duplicate IDs, and storage/hash-chain failures before any governance state transition. The append is one event after complete validation.
- Regression coverage: success path and immutable proof-registry check; unknown assessment/occurrence rejection; unregistered versus registered-but-unlinked evidence rejection; duplicate evidence references; hash-chain verification and no-promotion assertions.
- Implementation branch: feat/e001-e020-governed-evidence-review. Commits include 74ea57f4fdd8803b7eba7d9a470b9ad755ad4a55 (implementation), 131c012aec5cb6e7c47f040e006903ca73189116 (tests), 69c0c360625406b70e378a8f4fe7e95a58131d1d (CI), c5683f3ba1597fe2f2c3f0f7fe2f687860ac5227 (contract), f6bc33775872b60002f07690d115b1baadf2d238 (unlinked-evidence fixture), 141b01b91e8df43880e72cd8308669a1a24857b0 (reject failed assessments), 9a0202457be6b1751ed48ebc6fb93f7ce76f6a32 (strict explicit occurrence selection), and 23a86d3ea0bd2b662d14e53652a068e2e26fb43f (test import cleanup).
- Verification: exact-head hosted CI pending. No local pytest execution is claimed. No event mapping or coverage dimension is promoted. No P=NP or P!=NP result is implied.


## 19. E001-E020 to IRRL invitation handoff

- Baseline: PR #1027 merge commit `f9f75120e31c707ea548e1753b6fbd281816ac91`.
- Objective: connect the existing ResearchEventStore evidence-review request to the established IndependentReviewGateway without inventing a second review system.
- Implementation: `IndependentReviewGateway.create_invitation_from_evidence_review_request` verifies the complete source session, resolves exactly one review request and assessment, checks candidate occurrence membership, claim statement digest, registry-state digest, and each EvidenceRecord digest/provenance tuple. It creates an IRRL invitation whose dossier digest is the source review-request event digest.
- Replay control: a new SQLite `irrl_invitation_sources` table enforces a unique source review-request ID in the same transaction as invitation and IRRL event insertion. A request cannot create two invitations with different invitation IDs.
- Governance: no claim transition, evidence promotion, source authentication, or scientific-truth assertion. The existing IRRL human reviewer, conflict declaration, report, and independent audit workflow remains authoritative for review activity.
- Regression coverage: successful digest-pinned handoff; duplicate source-request replay rejection; stale registry state rejection; unknown request rejection; no invitation write on validation failure; IRRL event-chain integrity.
- Verification status: hosted PR checks pending. No local test execution is claimed. No P=NP or P!=NP result is implied.

PR #1029 — nontrivial DRAT fixtures and deletion-witness correction

- **Scope:** PR #1029, branch `fix/r25-nontrivial-profile-fixtures`. Initial reviewed head: `a2881398e1de197582aca5b5ecd225b018ab37ae`. The branch replaces E18's earlier trivial-UNSAT positive fixtures with proof-sensitive cases.
- **New failure analysis:** static review found the unit-deletion fixture used `d 3 0`, although the source unit clause is `1`; it therefore tested an absent deletion, not unit-deletion semantics. The present-clause and duplicate-clause traces attempted unrelated `4` / `-4` additions, so their outcomes were not isolated to the targeted deletion operation.
- **Repair:** unit deletion now targets `d 1 0`, followed by an addition of `1` whose RUP validity depends on the unit remaining in the database. Present-clause deletion now removes the sole `1 2` occurrence and then attempts `2 3`, which is invalid without that clause. Duplicate deletion removes one of two identical `1 2` occurrences, leaving the second occurrence necessary for `2 3` to be RUP. Both non-unit cases then use the separate four-clause `5,6` core and the valid `5`, `-5`, empty-clause refutation so the final verdict isolates deletion behavior.
- **Reference verdict contract:** the truncated-proof fixture has checker-specific expectations: Rust/C++ reject the incomplete trace, while DRAT-trim is INCONCLUSIVE if it emits no unique complete `s VERIFIED` / `s NOT VERIFIED` marker. A nonzero exit code alone is not a semantic verdict. The runner now parses only one exact status line and retains stdout/stderr bytes as base64 plus SHA-256 and bounded previews.
- **Commits:** `9a0c9454ec46b91ee48d1896136e1cc8c94b6762` (fixture, verdict, and raw-output repair); `191163247d9f8ef41fa280a688eb76e0c2177fe2` (E18 contract documentation).
- **Verification:** hosted CI for the final branch head is pending. No local Rust/C++ checker execution or pinned-reference verdict is claimed by this entry. The fixture reasoning is a test-design review, not independent reproduction or proof of checker soundness.
- **Remaining obligations:** inspect exact-head CI; review the resulting E17/E18 artifacts and all process digests; confirm the three-way outcomes for the nontrivial proof fixtures; retain the horizontal-tab profile divergence; complete independent reproduction and formal soundness/refinement obligations. Do not promote DRAT profile coverage or any P-vs-NP claim from the existence of these fixtures.


## 20. PR #1023 — R25-11 deletion probes and reference-verdict parser hardening

- Scope: PR #1023, branch `research/r25-11-deletion-multiplicity-fixtures`. Initial inspected head `a49ebefdc770ebf511ebb8bb5a70db93271f0126`; base `8700cf736f1e34aec53d41941171581c518e38dc`.
- Existing R25-11 work adds four observational probes: one, two, and three deletions against duplicated source clauses, plus source-unit deletion under pinned DRAT-trim forward-UNSAT mode. Probe records preserve formula/proof SHA-256, each checker mode, raw stdout/stderr, exit codes, and intentionally avoid assigning an expected verdict before adjudication.
- Additional defect found during review: `parse_reference_verdict` used substring matching. This could accept a status token embedded in diagnostic text, and it did not treat contradictory status lines as ambiguous. Root cause: evidence parsing did not enforce the reference's complete status-line grammar.
- Repair hypothesis A (accepted): collect exact trimmed status lines and accept only exactly one recognized marker. Hypothesis B (rejected): retain substring matching and rely on surrounding test fixtures; this leaves ambiguous or embedded status text able to influence semantic classification.
- Repair commits: `db017cd5b4fdafb5535a35c3653bc616ba64de5c` hardens the parser; `6b94a4cf3d598ef195c6b8e874b56aebf1eeaf57` adds regression cases for embedded/extra text, contradictory markers, and surrounding whitespace. Follow-up `86a9e2a0ec297e3c1ea8ca2a207489f0c6ae63e3` changes marker collection from a set to a list so repeated identical status lines are also inconclusive; `9d10567584297ada8c6fcae6b4d411a5b65a1f41` adds that regression.
- Documentation commit: matrix update records the parser contract and pending exact-head execution.
- Verification: GitHub Actions runs for the prior PR head were queued when inspected. The new exact-head workflow results have not yet completed; no passing test, lint, Rust, C++, Lean, or reference conformance claim is made here.
- Separate workflow-dispatch diagnosis: push-triggered runs of `.github/workflows/ci.yml` and `curriculum-evidence.yml` on the feature branch have no jobs because their push filters target `main`; the PR-triggered workflows are the relevant validation path. The zero-job push runs are not evidence of a source-code failure.
- Remaining obligations: inspect exact-head PR workflows and retained artifacts; adjudicate reference mode versus Rust/C++ mode semantics without majority voting; resolve unit-deletion behavior per explicitly named profile/mode; complete independent reproduction and formal soundness/refinement obligations. R25-11 remains IN_PROGRESS.


## PR #1023 — R25 verdict and byte-exact evidence hardening

- PR #1023, branch `research/r25-11-deletion-multiplicity-fixtures`, draft/unmerged. The R25 probes remain non-gating and no deletion semantics are frozen by this cycle.
- Confirmed evidence-integrity defect: the runner originally used `subprocess.run(text=True)` and retained only decoded output tails. That representation cannot substantiate a byte-exact/raw-output claim because decoding and newline handling can lose original byte identity.
- Repair: capture stdout/stderr as bytes; retain full streams in base64 with SHA-256 digests and bounded UTF-8 previews. Existing JSON `stdout`/`stderr` preview fields remain for compatibility. Commits: `7726bafc38dd1ee871e62ecfe8b6d1a815e0cfd5`, `9d9ea5cfde7cd760a952d7e6a9fce94c0c6c45a6`, `889ada4ae0de8397e7c4b1530ef8d47f9eee4af3`, and documentation commit `eb6314e4b0ea7495c9e61b381f2597839aa64b2c`.
- Reference verdict hardening: only exactly one complete `s VERIFIED` or `s NOT VERIFIED` line is accepted. Missing, malformed, repeated, or conflicting markers are INCONCLUSIVE; process exit code alone is not a semantic verdict. Tests and code commits include `bf8507132f22b26aa62101191a684307395a58b8`, `fb77e02f6ea18912e8fdbd50e49caeb2d4f95939`, `db017cd5b4fdafb5535a35c3653bc616ba64de5c`, `6b94a4cf3d598ef195c6b8e874b56aebf1eeaf57`, `86a9e2a0ec297e3c1ea8ca2a207489f0c6ae63e3`, and `9d10567584297ada8c6fcae6b4d411a5b65a1f41`.
- Checker mode metadata explicitly distinguishes pinned DRAT-trim `-f` from Rust/C++ default invocation. These are recorded as observational probes, not same-mode conformance verdicts. R25-11 remains IN PROGRESS pending interpretation of retained artifacts and pinned-reference review.
- Exact-head hosted Python tests, DRAT corpus, Rust/C++ checks, and artifact round-trip/tamper review are pending. No local or hosted PASS is claimed for the current head.


## PR #1023 — E18 fixture adjudication after strict CI failure

- Inspected exact pre-repair head 80b68bd4b7f79dce01cb1a91ccdeec3218a71ddb; strict DRAT job 162075743778 and fresh-hosted reproduction job 162075741094 failed at the E18 truncated-proof fixture. The run's E17 corpus passed 8/8; E18 had one failure.
- Observed result for reject-truncated-proof: DRAT-trim emitted no unique s VERIFIED / s NOT VERIFIED marker; Rust and C++ returned rejection. The previous runner incorrectly treated every null reference result as a failure even when the case was expected to be rejected by the other checkers. Root cause: a Boolean-only expected verdict contract could not represent a checker-specific INCONCLUSIVE result.
- Repair: E18 cases now carry an explicit per-checker expected-verdict map. null is preserved as an intentional inconclusive reference outcome; no process exit code is promoted into semantic rejection. Added regression tests for expected inconclusive, unexpected inconclusive, and ordinary three-way agreement.
- Additional fixture defect: present-clause-deletion used an already contradictory unit-clause source, so DRAT-trim could verify by trivial-UNSAT detection without relying on the deleted clause. Replaced it with a four-clause, two-variable UNSAT core with no unit-propagation shortcut; deleting one essential source clause precedes the terminal empty clause.
- Mode correction: E18 now runs pinned DRAT-trim in its ordinary backward-checking mode, matching the Rust/C++ default-mode comparison. The R25 forward -f deletion probes remain explicitly observational and mode-separated.
- Repair commits: runner 53e3ed94f133df9f83ba209391515d6a58497dc9; verdict regression tests 94e3134d8e97f89887a663faf82a66450e28930a. Documentation commits follow in this repair sequence.
- Verification status: repairs are pushed; exact-head workflow and retained evidence have not yet been inspected. No PASS is claimed. R25-11 remains IN PROGRESS; no normative deletion semantics, independent reproduction, or formal soundness claim is established.


### PR #1023 — mode-specific clarification after integrating current E18 baseline

- The initial truncated-proof no-marker observation was captured from the pre-repair E18 runner's forward (-f) DRAT-trim invocation. It is not evidence that the ordinary backward-checking reference mode is inconclusive for that fixture.
- Follow-up repair integrates the current 15-case E18 corpus from main, including the essential four-clause deletion fixture and explicit checker-specific expected outcomes for documented profile divergences. E18 now invokes default backward-checking mode; the four R25 probes continue to invoke forward (-f) and remain observational only.
- The expected truncated-proof result in default mode is explicit rejection by all three checkers, as declared by the current E18 corpus. Exact-head CI must confirm this; no pass is claimed.


### PR #1023 — hosted R25 artifact audit and fixture correction

- The fresh-hosted E19 artifact on head ffce2c1b74f557108f3b8b1df58a4348e9457766 passed its manifest checksum validation and reported E18 15/15, E17 8 cases, E23 128 cases, and E24 9 cases with zero reproduction failures.
- The same artifact exposed that the four non-gating R25 probes used complementary source unit clauses. DRAT-trim reported found complementary unit clauses before evaluating deletion traces. Therefore, those probe results are invalid as deletion evidence even though their raw bytes and checksums are intact.
- Replaced duplicate-deletion probes with the duplicated non-unit clause fixture and a deletion-sensitive RUP addition; replaced unit-deletion probe with a non-complementary unit source plus independent non-unit-propagation UNSAT core. Added regression tests that reject complementary-unit shortcuts and assert intended deletion multiplicity.
- New runner/test commits: 8f58ce3b08de5bc70b0d732f567bd6e1340f665c, 678a62ad9a62c029166b50864da1035d6be33d7c, 78505a76ed9c2a527b5de77f5af0a9f87fa393a8.
- Status: E18 and E19 hosted evidence passed on the prior exact head, but R25-11 remains IN PROGRESS until the corrected probes run at the latest SHA and their reference traces are inspected. No normative deletion semantics or P versus NP result is claimed.


### PR #1023 — R25 probe audit found trivial-UNSAT shortcut

- Exact artifact inspected from E19 run `52407038250`, artifact `18096901449`, produced on head `ffce2c1b74f557108f3b8b1df58a4348e9457766`. E17 (8 cases), E18 (15 cases), E23 (128 cases), E24 (9 cases), evidence validator, and SHA-256 manifest all passed. The summary recorded `manifest_checked=true` and `result=PASS`; every manifest entry recomputed successfully.
- The four R25 observations in that artifact were all accepted. Root cause: the R25 probe source formulas included contradictory unit clauses, allowing the reference to recognize a trivial UNSAT source before the deletion sequence was semantically tested. The E19 job's PASS therefore did not validate R25 deletion behavior.
- Repair: duplicate-deletion probes now use a five-clause two-variable formula with a four-clause UNSAT core and two copies of one essential clause. One deletion leaves UNSAT; deleting both copies makes the formula SAT. The unit-deletion probe now uses one source unit activating a conditional four-clause UNSAT core without a unit-propagation shortcut; deleting the unit makes the source satisfiable and tests the following re-addition.
- Added Python regression guards for nontrivial duplicate and unit-deletion fixture structure. The runner keeps R25 probes observational and mode-labeled (pinned DRAT-trim -f versus Rust/C++ defaults); no expected verdict or normative rule is assigned.
- Repair commits: probe fixture implementation `e4daa3a35b36aaaa3eeba7e06974561a514a36fe`; duplicate declaration cleanup `dd92c8e5bf15e531d932496362604539f6cd86a9`; fixture regression tests `fa799b47b165a9270b5aa942eb487e69866be48f`.
- Verification: new exact-head strict and E19 runs are pending. Do not reuse the prior E19 PASS as evidence for the corrected R25 probes. R25-11 remains IN PROGRESS.


### PR #1023 — complete RUP traces for duplicate-deletion probes

- A further fixture audit caught that an immediate empty-clause record is not a valid refutation witness for the four-clause core because the core is UNSAT without unit propagation. The duplicate-deletion probes now append the RUP unit additions 1 and -1 before the empty clause.
- With one duplicate source clause deleted, one copy remains and both unit additions are RUP. After deleting both copies, the first unit addition is no longer RUP or RAT; a third deletion is absent and leaves the same rejected state. The Rust/Python fixture regression asserts the exact deletion count and complete RUP trace.
- This is a fixture-construction correction, not an observed reference result. The latest exact-head E19 and strict differential runs must confirm the nontrivial probe outcomes and retain their raw evidence. R25-11 remains IN PROGRESS.


### PR #1023 — Rust semantic deletion regressions and final fixture alignment

- Added Rust regressions on nontrivial CNFs: deleting one duplicate preserves the essential clause; deleting both copies makes the terminal empty clause invalid; a third absent deletion is counted while a separate non-unit-propagation UNSAT core still permits a complete proof; source-unit deletion is ignored on a conditional nontrivial core.
- The R25 three-checker probe traces were aligned to complete RUP refutations (1, -1, empty) after the deletion sequence. The duplicate fixture now has a single two-variable UNSAT core with one duplicated essential clause; the unit fixture has a single source unit activating a four-clause conditional core.
- Relevant repair commits: e1ace516dae64a71d9e3ebbf2e013c82bca3e792 (Rust semantic regressions), c2df71af540b2dd3e7b9808ee4127c88c3ed9457 (complete RUP traces), 286ce664c7c3359c325d5e08d9541f2e0a6277d1 (fixture regression alignment).
- Verification remains IN PROGRESS at this point: exact-head hosted checks and fresh E19 artifact review have not yet completed. R25-11 remains IN PROGRESS; no normative DRAT deletion rule or P-vs-NP result is claimed.


### PR #1023 — R25 evidence-validator coverage repair

- Follow-up inspection found that `tests/drat17/validate_reproduction_evidence.py` validated E17/E18 expected cases, E23, E24, and artifact hashes but did not inspect the separate `r25_deletion_probes` collection. Thus, the R25 records could be present in a manifest-valid artifact without their internal byte-level evidence being validated.
- Added `validate_r25_probes`: requires four named records in order; binds CNF/proof hashes to the committed `r25_probe_fixtures()`; verifies recorded checker modes and pending-review status; rejects embedded expected verdicts; decodes stdout/stderr base64; checks SHA-256 and bounded previews; recomputes DRAT-trim status from retained raw bytes; and checks Rust/C++ verdicts against exit codes.
- Extended the adversarial validator self-test to reject a missing R25 probe, a substituted fixture hash, tampered raw output, and premature adjudication. Added R25 probe count to the summary output.
- Changes are on the PR branch. Exact-head CI and the new E19 artifact must validate this new validator; no local test result is claimed. R25-11 remains IN_PROGRESS and no normative deletion semantics are promoted.


### PR #1023 — checksum-verified R25 observations at head 382ed740

- E19 workflow run `52408071647` completed successfully at exact source head `382ed740805018250e84a62dc7c5c9a6d6f0be88`; artifact `18095649769` (`e19-independent-drat-reproduction`) was downloaded and its `SHA256SUMS` manifest verified for all eight listed files.
- E18 contained 15 cases with zero failures and four R25 probes. I decoded each R25 checker stdout/stderr base64 stream and independently recomputed its SHA-256.
- Observations: duplicate delete-once accepted by DRAT-trim/C++/Rust (one deletion); delete-twice rejected by all three; delete-three-times rejected by all three with the third deletion absent; source-unit deletion accepted by all three, with C++/Rust reporting one ignored unit deletion. DRAT-trim logs show forward verification/core processing, not the initial-formula shortcut.
- Scope limitation: DRAT-trim used `-f` and Rust/C++ used default modes. These are observational outcomes, not same-mode equivalence or normative DRAT profile conclusions.
- The R25-aware validator was added afterward. Fresh E19 exact-head execution at `110bda68e812121a0ad48cd914f114483b06640d` is still pending; therefore this artifact does not verify the new validator. R25-11 remains IN_PROGRESS.


### PR #1023 — Rust R25 regression witness correction

- Exact-head CI at `b1d01c9b5f9686433cd6d960e4d55cfe7e65c75d` failed `deleting_duplicate_source_clause_preserves_multiplicity_and_core_soundness`: the test deleted one duplicate from a non-unit-propagation UNSAT core and immediately added the empty clause. Rust correctly rejected line 2 because the empty clause was not RUP or RAT; the witness lacked the intermediate unit derivations.
- The Python R25 delete-once fixture already used `d 1 2 0; 1 0; -1 0; 0`. Updated the Rust regression to use the same proof sequence, retaining the deletion/multiplicity assertion and avoiding an invalid proof shortcut.
- The same run's Lean-generated CNF fixture job failed on `cargo fmt -- --check`, identifying two rustfmt layout differences in the Rust test block. Applied the formatter's exact multiline layout. No production logic, acceptance rule, or CI gate was weakened.
- Repair commit: `4ce5ea5791de74d923f9118aadf19d2afedef7e3`. Fresh exact-head CI is required before this repair can be marked validated.


### PR #1023 / Ω∞ universal eventuality implementation cycle

- Repository: `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`; PR #1023; branch `research/r25-11-deletion-multiplicity-fixtures`.
- Baseline exact head: `dd947d89fbd15b9e5f1c97d639af7f01f7f19c8d`; PR open/draft, not merged.
- TGA-Ω inspection found that the requested universal eventuality architecture is not an empty greenfield gap. The repository already contains the canonical 160-event catalog, catalog and event schemas, a 160-row universal registry, a six-dimension coverage contract, TGA dimensions, an executable registry validator, a ResearchEventStore persistence bridge, and Rust event classification/input-integrity components. These are the authoritative assets and must be extended, not duplicated. The validator explicitly distinguishes metadata mapping from runtime handler coverage.
- The required named deliverables are already present under `research/p-vs-np/eventuality/`: master matrix, catalog, catalog schema, event schema, state-transition model, coverage requirements, failure-injection plan, recovery/replay plan, and acceptance tests. This cycle therefore focuses on closing concrete implementation and exact-head verification gaps rather than creating parallel copies.
- Baseline CI failures: three Rust test jobs failed on one shared regression. The Rust test removed one duplicate source clause and then attempted to add an empty clause without the unit derivations required to establish RUP. The production verifier correctly rejected that invalid proof step. Registry-contract passed; other independently completed C++/Rust differential, sanitizer, pinned-reference and Lean checks included successes, but the failed Rust tests prevent acceptance.
- Corrective commit: `3c0a21033976730eae7806e40f891e81d81de2cc`. The regression witness now derives `1` then `-1` before the empty clause. No production DRAT acceptance rule, CI gate, or expected reference verdict was weakened.
- Failed hypothesis preserved: the earlier status narrative said the test had already been repaired, but the exact checked-in source disproved that assumption. Exact source and hosted logs supersede the prior narrative; the repair was reapplied against the observed source.
- Evidence boundary: the test correction is IMPLEMENTED, not yet exact-head TESTED. Independent reproduction, formal proof of the executable checker, and universal eventuality coverage are NOT established by this repair. No P vs NP conclusion is claimed.
- Next gates: inspect all workflows on the new exact head; validate catalog/registry/schema linkage; execute Rust tests, formatting and Clippy; inspect E19 artifact and run the hardened R25 evidence validator against the exact-head artifact; update event coverage only from concrete handler/test evidence. PR remains open and unmerged.


#### Ω∞ registry coverage audit correction

A machine read of the canonical `UNIVERSAL_EVENTUALITY_REGISTRY.json` at the current branch head confirms 160 catalog entries and 160 registry rows, but all 160 are `UNMAPPED`; each of the six coverage dimensions is `NOT_IMPLEMENTED` for all 160 rows (0/160 PASS). Thus the catalog, schema, matrix, and validator are implemented as inventory/contract artifacts, but universal runtime handling, evidence persistence, recovery, and governance are not implemented or tested by this registry. Do not describe the 160-event system as runtime complete. The validator correctly prevents fabricated PASS records and distinguishes catalog integrity from executable coverage. The next architecture phase must map a bounded, evidence-backed subset to existing Rust handlers and tests, then expand incrementally; R25's local regression does not change these coverage counts.
### PR #1024 — inherited resource-limit enforcement regression increment
 
- **Exact source commit:** `70744483534396e2f32376b87aae56e708fa496d`.
- **Transformation:** added direct tests for inherited `RLIMIT_AS` and `RLIMIT_NOFILE` values and an actual over-limit file-write attempt under `RLIMIT_FSIZE`. The pre-existing CPU-busy-loop test covers `RLIMIT_CPU`; zero-value validation covers all four limit fields.
- **Evidence status:** source and tests inspected at exact commit. No hosted pull-request run is listed for this SHA. Prior GitHub Actions runs on the preceding SHA concluded `action_required` with no jobs, so they provide no test evidence. No local cargo execution is claimed.
- **Newly closed coverage gaps (implementation only):** explicit test cases now exist for the configured address-space, open-file, and file-size limits. Execution status remains NOT_TESTED on this SHA.
- **Remaining obligations:** execute rustfmt, all-target tests, Clippy, and adversarial descendant tests on the exact head; resolve GitHub Actions approval/blocking; independently reproduce; preserve scope limitations.
- **Status:** IMPLEMENTED; NOT_TESTED on exact head; UNDER REVIEW.


### E25-07 — typed solver termination and output classification — IN PROGRESS

- **Repository / branch:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, `feat/e25-07-solver-exit-classification`.
- **Baseline:** `6e53d6f11ade289a4b21e4151cbc990c137276f6`.
- **Implementation:** Added a Rust typed classifier for normal exit codes, Unix signal termination, unknown termination, timeout, truncated output, malformed solver status, and SAT/UNSAT/UNKNOWN status text. It explicitly treats SAT and UNSAT as reported-only outcomes; downstream witness/proof verification remains mandatory.
- **Compatibility:** Existing E25-04/E25-05 public result structs and runner APIs are unchanged.
- **Tests:** Unit regressions are authored for nonzero exits, signal/unknown, malformed and duplicate status records, timeout/truncation precedence, and reported-only SAT/UNSAT states. Exact-head CI has not yet run.
- **Evidence boundary:** Source implementation only; rustfmt, Rust tests, Clippy, independent reproduction, and adversarial OS-signal verification are PENDING. No status is promoted to verified SAT/UNSAT.
- **Governance:** UNDER REVIEW.


### E25-07 failure-driven repair — exact head pending

- **Failed baseline:** `80748304fe362a1d96bb3b7cbcf3fe8eb60b9081`.
- **Failure:** Rust compiler E0004: guarded nonzero exit-code match was not exhaustive; `cargo fmt --check` also rejected unformatted assertions. This prevented dependent Rust-based differential and Lean-bridge steps from executing their intended verification.
- **Repair hypothesis:** Replace the guard with explicit exhaustive enum matching and format the complete module. This preserves semantics and does not relax CI.
- **Rejected approaches:** Do not treat downstream failures as independent DRAT or Lean semantic defects when their logs show the Rust compile prerequisite failed. Do not skip formatting or weaken CI.
- **Corrected commit:** `ed6e3a06da874885e37b857cc384d8ee7bbff142`.
- **Added tests:** Boundary nonzero codes and Unix signal extraction in addition to existing status/timeout/truncation cases.
- **Evidence:** New exact-head workflows are queued; no corrected-head pass is claimed. Independent reproduction remains outstanding.
- **Module 12 scope:** E25-07 remains a classifier-only slice, not a complete E001–E160 mapping, dispatch, durable event lifecycle, or TECT-X governance implementation.
- **Status:** IMPLEMENTED; VERIFICATION PENDING; UNDER REVIEW.


### E25-07 follow-on regression coverage — commit `50fb0784e31a4425c98eac84316baac589f8178d`

The classifier now exposes `classify_exit_status` to preserve native `ExitStatus` signal information, and tests normal exit, nonzero exit, signal termination, missing status values, unexpected output records, abnormal-termination precedence, and integer boundary exit codes. The existing E25-04/E25-05 runner result types remain unchanged. These tests are authored; the current-head hosted workflow result is still required before marking them passed.

### PR #1030 — E25-06 process-group identity preservation

- **Observed source head:** `6e0e21524e2e6070990af9e9ccd7946883e6baf8`.
- **Root cause:** Normal completion called `Child::try_wait()` before group cleanup. Because this reaps the leader, a theoretical PID/PGID reuse window existed before the subsequent negative-PGID signal.
- **Repair:** Commit `f73249fe8ad5e19784f6e74e64d05377b23a4ba8` adds `waitid(WNOWAIT)` observation and defers `Child::wait()` until after process-group termination. Adds a regression for repeated non-reaping observation and final exit status.
- **Verification boundary:** At new head `f73249fe8ad5e19784f6e74e64d05377b23a4ba8`, the connected GitHub view reports no push or pull-request workflow runs and no commit status contexts. No exact-head Rust formatting, tests, or Clippy result is claimed.
- **Residual limits:** Process-group escape, aggregate process-tree quotas, namespace/seccomp/cgroup containment, resource-exhaustion fault injection, worker panic injection, concurrency stress, durable per-invocation event persistence, TECT-X authorization, and independent E25-06 reproduction remain outstanding.
- **Status:** IMPLEMENTED; EXACT-HEAD VERIFICATION PENDING; UNDER REVIEW.


### PR #1030 — merge completion and unresolved CI failure

- **Merge commit:** `e48bb13640c2fcae19795a66d92332cdb074e03b`.
- **Branch integration:** The PR branch had diverged from `main` (33 ahead / 19 behind). A two-parent merge commit integrated the current `main` tree and the E25-06 branch changes. GitHub reported the PR mergeable after integration; PR #1030 was then merged successfully.
- **Observed workflow failure:** On pre-merge head `399655ed4e5ff87700d701731279ef713b0efd2a`, push runs `52419438661` (`ci.yml`) and `52419440449` (`curriculum-evidence.yml`) completed with conclusion `failure` at the same second they started. Their jobs endpoints returned empty arrays. Rerun requests returned 403, `This workflow run cannot be retried`. No job logs exist in the exposed records; root cause remains UNKNOWN.
- **Post-merge verification:** The connected GitHub status view returned no push or pull-request workflow runs and no status contexts for merge commit `e48bb13640c2fcae19795a66d92332cdb074e03b`. Exact-merge-commit Rust formatting, tests, Clippy, and independent reproduction are therefore NOT VERIFIED.
- **Disposition:** PR MERGED; Module 12 IN PROGRESS; E25-06 acceptance NOT COMPLETE. Do not convert unknown workflow failures to pass or attribute them to source code without job evidence. Residual process containment, dedicated fault injection, durable event/TECT-X integration, and independent reproduction remain open.


### Module 13 — durable E001–E020 TECT lifecycle integration (verification pending)

- **Baseline:** merged main tree `be25f293e8a492b68e5e2c8068669b4aa6f203ac`.
- **Observed gap:** the repository already persisted Rust E001–E020 candidate assessments and evidence-review requests, and had a TECT controller, but TECT lifecycle decisions themselves were not persisted in the authoritative ResearchEventStore. The controller's save/load JSON file was not the same authority as the session event chain.
- **Repair:** added `src/imia/tect_event_lifecycle.py`. Proposals and transitions are appended as hash-chained events; TECT state is reconstructed from the verified event history. SUPPORTED/REPRODUCED require a matching prior evidence-review request, claim-linked registered evidence, and matching evidence digests. Replay repeats the review-linkage checks.
- **Implementation commits:** adapter `6d174222e8bf88d1e45a5008a58ec30deea10c4a`; replay hardening `d86dd4b526c527ba56a8714386597e39b23fe011`; regression tests `c681e96951ee9ca209af63c1cc4e1c7bf7eb096b`; Module 13 scope document `b6cd20e65dee7557755e837116f2abc9fce923dd`.
- **Tests authored:** durable reopen/replay, no silent ProofRegistry promotion, missing review request, unresolved/empty evidence, mismatched claim/request, reproduction-record requirement, duplicate proposal, invalid transition, fail-closed replay without review linkage, and injected concurrent append invalidating stale preflight.
- **Rejected shortcut:** do not treat the pre-existing in-memory Controller or a caller-saved JSON snapshot as durable session governance. Do not mutate ProofRegistry automatically based on a TECT event.
- **Residual risks:** actor identity/role authorization is not authenticated; registry state is caller-managed and not atomically snapshotted with ResearchEventStore; append atomicity is per event only; source authenticity is not established by hashes; concurrent-writer, interruption, registry-drift, and tampered-mapping failure injection remain pending; independent exact-SHA reproduction and formal refinement proof are not performed.
- **Evidence status:** implementation and tests authored; no test pass claimed until hosted exact-head checks complete.
- **Governance:** Module 13 IN PROGRESS; no canonical E001–E020 coverage row is promoted to PASS by this integration.


### Module 13 — durable E001–E020 TECT lifecycle, approval, and recovery hardening

- **PR:** #1038, draft/open/unmerged; branch `feat/module-13-durable-e001-e020-lifecycle`.
- **Baseline:** `be25f293e8a492b68e5e2c8068669b4aa6f203ac`.
- **Initial CI root cause:** Module 13 focused pytest passed 49 tests at the earlier implementation head, but Ruff failed because the new workflow linted unchanged repository files with pre-existing Ruff findings. The new adapter/test findings were fixed and the workflow lint scope was narrowed; no unrelated source was reformatted.
- **Architectural correction:** reuse ResearchEventStore, CampaignEvidenceRegistry, TECT Controller, and existing ApprovalRegistry. TECT event log remains authoritative for projection replay. Claim/evidence/registry digests are checked on transitions and replay.
- **Governance correction:** all state transitions require one-time ApprovalRegistry authorization; request digest binds exact session/claim/action/requester/rationale/evidence/review/reproduction/registry/commit. Self-approval is rejected. Approval intent is persisted before consumption; denial is separately recorded; final transition records consumed approval and signed historical recovery snapshot.
- **Historical approval replay:** `ApprovalRegistry.restore_verified_snapshot` validates historical snapshots using the host-held trust root. Replay compares historical and current approval records and requires a valid current audit chain.
- **Recovery correction:** unresolved intent with ISSUED approval can only be resumed against the same request and snapshot. A terminal/consumed approval without a committed transition blocks replay for manual reconciliation; approval reuse is prohibited.
- **Reproduction correction:** REPRODUCED resolves a CampaignExecutionRecord in CampaignEvidenceRegistry and requires `validate_campaign` to pass, including independent implementation/operator/environment and matching output payload/digest.
- **Negative-result correction:** failed preflight/authorization/append attempts are retained as TECT rejection/authorization-failure events when the event store remains available. If the store itself is unavailable or corrupt, no durable rejection claim is made.
- **New adversarial tests authored:** approval missing/revoked; invalid review/evidence binding; changed registry snapshot; campaign reproduction; recovered ApprovalRegistry replay; post-consumption append failure; pending consumed approval blocks replay; interleaving writer; invalid transition.
- **Key commits:** lint correction `57543f0cc0424ff7261cadc97bc05b04f900c529`; authenticated approval integration `7d4b82d59859466b19f00a2fd43c5e9b33f01c26`; approval-bound replay `02b4286fdb0e18d1931e7d7a9b251bdc15dba7e6`; durable rejection handling `c3429c712d25222ec2d1694e2ba42c08ade0f34b`; authorization intent/snapshot recovery changes include `12f9d626cf2fc3ccada245e1d07d3bffbff87efd`; latest code/test changes are subsequent branch commits.
- **CI evidence:** initial workflow runs `52434953758` and `52434941051` show pytest success (49 tests) and Ruff failure. Recent push-triggered CI/curriculum workflow failures exposed no jobs or logs; root cause UNKNOWN. At implementation head `4bbbdb9f71ea3064001b177d82093d1b07460d8c`, focused run `52440606343` was QUEUED. Expanded recovery/provenance tests have not yet been observed passing; no exact-head pass is claimed.
- **Residuals:** signing key custody/identity authorizer are host trust boundaries; consumed-approval append failure requires manual reconciliation; multi-store atomic commit is absent; formal refinement proof and independent exact-SHA reproduction are pending.
- **Status:** Module 13 IN PROGRESS; no canonical E001–E160 event row or six-dimensional coverage entry is promoted to PASS.


#### Module 13 recovery API and latest exact-head disposition

- Added `restore_approval_registry_from_session`: restores the latest host-signed ApprovalRegistry snapshot from session events and verifies append-only snapshot event-history continuity.
- Added `recover_pending_tect_transitions`: resumes only ISSUED approvals whose request and historical snapshot match the durable intent; terminal approvals are never reused.
- Added regression coverage for interruption before approval consumption (resumable) and after approval consumption (manual recovery required). Test code is authored; current-head execution is pending.
- Latest documentation head: `3646e1592219d191630bcaad162540da15528e5f`. Focused run `52440135648` is QUEUED. Push workflow runs `52440132853` and `52440134202` failed with empty jobs arrays and no logs; cause UNKNOWN.
- Module 13 remains IN PROGRESS; no latest-head test pass, independent reproduction, or formal proof is claimed.


### Module 13 continuity — pending-intent recovery hardening

- **New code:** `restore_approval_registry_from_session` reconstructs the latest host-verified ApprovalRegistry recovery snapshot embedded in the ResearchEventStore journal and checks that successive snapshots extend one append-only approval audit chain.
- **Recovery contract:** `recover_pending_tect_transitions` resumes only an authorization intent whose approval is still ISSUED and whose exact request and historical approval record match. CONSUMED/REVOKED/EXPIRED approvals block recovery; no terminal approval is reused.
- **Replay contract:** ordinary `replay_tect_controller` fails closed when an unresolved authorization intent remains. The explicit recovery path is the only operation allowed to process a still-ISSUED pending intent.
- **New fault injection:** pre-consumption interruption is recoverable from the durable ISSUED snapshot; post-consumption/final-append interruption preserves a terminal approval snapshot and is blocked for manual review/new approval.
- **Evidence boundary:** these are scoped Module 13 TECT audit events and are not canonical E001–E160 classifications. No canonical event row or six-dimensional coverage measure is promoted to PASS.
- **Verification state:** tests authored; exact-head execution, focused CI, independent reproduction, and formal refinement proof remain pending. Prior push-triggered CI/curriculum workflow failures with empty jobs/logs remain UNKNOWN, not source-level failures or passes.
- **Remaining risks:** requester identity is still caller-labelled; approver identity depends on host `authorize_approver`; signing-key custody/external ledger reconciliation and CampaignEvidenceRegistry cross-store atomicity are not solved; Rust-native lifecycle and Lean proof obligations remain open.


### Module 13 — provenance and replay gate update

- Durable proposal creation now rejects a missing or malformed exact commit SHA and persists the rejected attempt without creating a claim proposal.
- Ordinary TECT replay rejects unresolved authorization intents. The recovery-only path permits processing a pending intent only when its approval remains ISSUED and the exact request and historical signed approval record match.
- Added regression coverage for missing proposal provenance, interruption before approval consumption (recoverable), and interruption after consumption (terminal approval is not reused and manual reconciliation is required).
- Exact-head workflow remains pending; the latest observed focused run before this register update was `52440606343` at implementation head `4bbbdb9f71ea3064001b177d82093d1b07460d8c`.


#### Module 13 scoped taxonomy and exact-input provenance

- Added the six-entry local `MODULE_13_EVENT_CATALOG.json` and schema; `scripts/validate_module13_event_catalog.py` enforces uniqueness and agreement with runtime `EVENT_SCOPE_IDS`. Canonical E001–E160 remains unchanged; emitted TECT records use canonical `UNCLASSIFIED` with investigation required until taxonomy review.
- Extended `EVENT_SCHEMA.json` with optional `event_scope_id`, `classification_status`, and `investigation_required`; each stored TECT payload contains a schema-conforming `event_record` projection.
- Governed decisions bind to exactly one prior candidate-only `CNF_INPUT_ASSESSMENT_RECORDED` event; persist assessment ID and exact input digest, and revalidate during replay.
- Proposal validation failures now append `TECT_X_CLAIM_PROPOSAL_REJECTED` instead of disappearing.
- Exact-head tests/catalog validation/Ruff are pending. No current-head verification or coverage PASS is claimed.

- **M13-13 lesson:** a valid one-time approval record alone is insufficient; every committed TECT transition must resolve to exactly one prior durable authorization intent, and every authorization-failure disposition must resolve to its intent and signed historical snapshot. Orphan/mismatched records are rejected during replay. Tests remain authored pending exact-head CI.

#### Governance-boundary correction

The earlier Module 13 residual stating that no actor identity/role authorization was authenticated is superseded for transition approvers by the ApprovalRegistry integration: approvers are checked through the host authorization callback and one-time signed approvals, with requester/approver separation. Requester labels remain caller-supplied audit metadata. Host identity-provider correctness and key custody remain explicit trust boundaries.


#### Module 13 final scope hardening

- Runtime event types now map to six stable local IDs (M13-TECT-001..006), checked against a JSON Schema-backed local catalog validator. Canonical event IDs remain UNCLASSIFIED until approved by the E001–E160 taxonomy authority.
- EVENT_SCHEMA now supports optional scope ID, classification status, and investigation flag; TECT payloads contain a schema-conforming `event_record`.
- Proposals require exact commit SHA; failed proposal attempts are persisted. Governed decisions bind to one candidate-only CNF assessment and its exact input digest.
- ApprovalRegistry audit-chain integrity is checked before intent creation; historical signed snapshots are validated and required to extend current audit history. Transition/failure/rejection records link to authorization intent via `supersedes`.
- New negative tests cover missing proposal commit, tampered approval audit, local catalog mismatch, and emitted event-schema conformance. Latest exact-head focused CI remains queued.

- **M13-14 lesson:** binding only a review-request UUID is insufficient. The approval digest must bind the assessment event digest, exact input SHA-256, and selected candidate occurrence IDs. TECT replay rechecks the review-to-assessment event link and occurrence membership; substitution regression tests were added.

#### Exact reproduction and lifecycle scope

Independent campaign reproduction is now bound to the exact CNF assessment input digest via `CampaignExecutionRecord.configuration.input_digest`; a different-input reproduction is rejected and tested. The current Module 13 slice governs TECT claim lifecycle only, not the full CREATED→CLOSED experiment lifecycle or all exception states.

- **M13-15 lesson:** a reproduction output matching the primary output is not sufficient if the independent run's input identity is absent or differs. The reproduction artifact now carries an optional input SHA-256 for backward compatibility; TECT `REPRODUCED` requires it to equal the exact assessment digest and the primary campaign configuration digest.

The `ReproductionArtifact` now carries its own optional `input_digest`; Module 13 requires it to be present and equal the CampaignExecutionRecord configuration and the exact reviewed CNF assessment digest for REPRODUCED transitions.


### Module 13 exact verification and open obligations

- **Event dispositions:** 12 PASS / 3 BLOCKED. M13-08 requester identity/role-policy authority remains incomplete; M13-09 cross-store atomicity remains incomplete; M13-13 still needs explicit orphan/duplicate-intent fault-injection cases.
- **Classification:** all 6/6 Module 13 event types validate against local M13 scope IDs. Canonical E001–E160 mapping remains 0/6; the TECT-local event types remain UNCLASSIFIED pending taxonomy review.
- **Coverage:** six-dimensional detection/classification/handling/evidence/recovery/governance numerators are NOT MEASURED because a complete verified event-to-dimension mapping for the 15 scoped eventualities is not implemented. Do not compute or claim aggregate C_Ω.
- **Independent verification:** independent exact-SHA reproduction NOT PERFORMED; Lean refinement proof NOT PERFORMED. Module 13 remains IN PROGRESS.


### Exact-head verification record

- Focused Module 13 workflow `52443880180` passed at exact source SHA `7f04931f1f2dd2efcfba7514b942a8bc4e5fa729`: lifecycle/persistence tests, 6/6 scoped event catalog validation, and Ruff.
- The same SHA's push-triggered `ci.yml` and `curriculum-evidence.yml` runs failed with empty job listings and no logs; root cause UNKNOWN. Keep these as unresolved workflow evidence, not source-code pass/fail findings.

- **M13-13 closure lesson:** a transition must have exactly one preceding intent; an authorization-failure disposition must also resolve to exactly one prior intent and a verified approval snapshot. Added orphan-failure and duplicate-intent fixtures; focused exact-head workflow `52444424740` passed at `7b50bc0ac151c69071fb43dd3e6f1a08679c0f27`. Current event-row disposition: 13 PASS / 2 BLOCKED.


### E001-E020 assessment-envelope hardening — PR pending

- **Baseline:** `be25f293e8a492b68e5e2c8068669b4aa6f203ac` (main after PR #1035).
- **Observed gap:** The existing Rust-to-ResearchEventStore adapter checked core fields but accepted unknown envelope fields, duplicate event IDs, inconsistent status/parse-error combinations, and unbounded candidate evidence. This left malformed or resource-amplifying reports able to enter the durable audit store as candidate events.
- **Repair:** Added exact v1 envelope/candidate field validation; E001-E020 scope and uniqueness; E001 presence for successfully parsed input; lowercase SHA-256 checks; status/parse-error/canonical-digest consistency; and 1-20 candidate, 64-evidence-item, 4 KiB/item, 64 KiB total evidence bounds.
- **Tests authored:** Unknown fields, malformed canonical digest, inconsistent parse status, duplicate candidate ID, extra candidate fields, missing E001, oversized evidence, rejected-input envelope, and fail-closed no-write assertions.
- **Authority boundary:** No evidence is promoted, no CampaignEvidenceRegistry state is mutated, and no TECT-X transition is invoked. This validates report shape and bounds; it does not authenticate the Rust executable or prove that the supplied report corresponds to source bytes.
- **Exact branch head:** `f391089d19cc451c70c54cdfd17ad218ca4c7cbe`.
- **Verification:** Hosted PR checks not yet observed. No local pytest result is claimed. Module 13 remains IN PROGRESS; six-dimensional registry coverage is unchanged.


### PR #1037 source-digest binding repair — verification pending

- **Baseline:** PR #1037 branch prior to source binding; observed head was `f37e708655de428fbdb84ff44758414fc2d0fc5a`.
- **Observed failure:** `persist_assessment` accepted a report with any syntactically valid 64-character `input_sha256`; it had no original DIMACS bytes and therefore could not verify that the report referred to the actual input.
- **Repair:** Added required `source_bytes: bytes`; recompute SHA-256 and compare before occurrence creation or store append. Updated every known test/IRRL fixture and the Rust CLI-to-ResearchEventStore CI smoke path to pass the exact bytes read by the Rust CLI.
- **Regression coverage:** digest mismatch and wrong-type source bytes fail closed with no write; existing successful, rejected-input, review-request and IRRL fixtures now provide source bytes. The rejected-input fixtures use malformed DIMACS bytes and matching digests.
- **Residual limitation:** Matching the digest binds source identity to supplied bytes, but does not authenticate the Rust executable or prove that a caller-supplied event list was actually emitted by that executable. Independent executable provenance / replay remains outstanding. Canonical digest semantics also remain a separately computed classifier output.
- **Exact current branch head:** `4f2a82f6d599ea18c3b7b32cca0950adddf1792b`.
- **Verification:** Hosted Actions runs and status contexts were not returned for this head at inspection. No pytest, Ruff, Rust, or independent reproduction pass is claimed. PR remains open; Module 13 and Module 12 remain IN PROGRESS.


### E001-E020 Rust EventJournal bridge — Module 13 implementation increment

- **Work item:** Rust-native bridge from the E001-E020 CNF classifier to the existing assurance EventJournal.
- **Baseline:** `c644ad4c75daefa72ccc6c51d531a769cc94b369`.
- **Implementation:** Added `rust/imia-cnf/src/eventuality_journal.rs` and exposed it from the CNF crate. The bridge recomputes the assessment from the exact source bytes and supplied classifier expectations before creating journal files. Each (event ID, input digest) gets a separate lifecycle journal with CREATED followed by INPUT_VALIDATED or INVALID.
- **Failure handling:** The append is resumable and idempotent for an exact matching record pair. Conflicting, malformed, or truncated history fails closed. Forged assessments and invalid commit identifiers are rejected before journal-root creation.
- **Evidence boundary:** Candidate evidence is content-addressed in the lifecycle journal; the full report and evidence strings still belong in the existing ResearchEventStore. The digest reference does not itself resolve evidence in CampaignEvidenceRegistry.
- **Authority boundary:** Verification and governance remain PENDING; no claim state, evidence promotion, TECT-X transition, or six-dimensional registry coverage is changed.
- **Tests authored:** Valid and rejected input lifecycle paths, exact Rust reclassification, forged assessment rejection, invalid commit rejection, idempotent retry, and corrupt-history rejection.
- **Verification:** NOT RUN at this commit. The Rust CNF workflow is expected to exercise the new module, but formatting, all-target tests, Clippy, and independent reproduction are not yet evidenced.
- **Status:** IMPLEMENTED; EXACT-HEAD VERIFICATION PENDING; Module 13 IN PROGRESS.


### PR #1039 — E001-E020 Rust EventJournal bridge repair cycle

- **Baseline:** `c644ad4c75daefa72ccc6c51d531a769cc94b369`; initial PR head `799061358926b059cf72fbc8db6bc9e62fa22836`.
- **Work item:** `feat/e001-e020-rust-event-journal-bridge`; Rust-native persistence adapter reusing `imia_assurance::eventuality::EventJournal`.
- **Observed failures:** Initial Rust CNF check failed at rustfmt. The assurance job passed compilation, unit tests, CNF runtime compilation/tests and ResearchEventStore CLI smoke, but Clippy rejected a library-visible test-only import/static and a nine-argument helper. Lean-to-Rust fixture validation did not reach its fixture step because its formatting gate failed first.
- **Repair hypotheses rejected:** Do not suppress Clippy with blanket `allow` attributes; remove test-only symbols from non-test builds and replace positional argument sprawl with a typed record context.
- **Corrections:** `b548982f3b691e3ca3ae0edb7af952c8e1fc7972` applies the test-only and typed-context refactor; `e951e00c44321075cb822ca7a98451d2f00b7230` applies the exact rustfmt layout; `6c8a555b68f944024c7aff287e67e2bfec385bbf` removes the unused `Ordering` import discovered by the next Clippy run.
- **Intermediate evidence at `e951e00c44321075cb822ca7a98451d2f00b7230`:** rustfmt PASS; all-target Cargo tests PASS; Clippy FAIL (unused `Ordering`). Universal registry contract PASS; catalog validation PASS; C++ CNF witness verification PASS; ResearchOS integration PASS. Rust assurance and Lean fixture follow-on checks were still running/queued at inspection.
- **Current final-head verification:** Pending; all earlier results are explicitly SHA-scoped and do not establish the final documentation head. No local execution claim; outbound network/DNS prevented cloning. No independent clean-room reproduction has been performed.
- **Residual eventualities:** Interrupted batch after one event journal append; crash-stale EventJournal lock file behavior; concurrent retry with identical versus changed metadata; read during partial append; timestamp syntax validation; full ResearchEventStore reference resolution; CampaignEvidenceRegistry resolution; TECT-X authorization; supersession/revalidation and archival linkage.
- **Authority boundary:** Candidate event journaling only. Verification and governance remain PENDING; no evidence promotion, claim-state mutation, TECT-X transition, or E001-E160 coverage PASS is asserted.
- **Next action:** Complete final-head rustfmt, all-target tests, Clippy, Rust assurance integration, and Lean-to-Rust fixture checks; then add failure-injection and independent reproduction evidence before accepting Module 13.
- **Curriculum:** Module 13 remains IN PROGRESS; Module 12 remains IN PROGRESS. No P-vs-NP conclusion is claimed.


### PR #1038 exact-head full-suite import-path repair — 2026-12-29

- **Observed baseline:** PR #1038 head `2dce94f1a9644c822ffcad13176e5a0ad51b1388`; branch `feat/module-13-durable-e001-e020-lifecycle`; current `main` is an ancestor and the branch is 234 commits ahead / 0 behind. No additional main synchronization is required.
- **Dedicated lifecycle evidence:** Module 13 workflow run `52485333574` passed all steps (focused persistence/lifecycle pytest, scoped catalog-to-runtime mapping, and Ruff).
- **Observed full-suite failure:** W8.6 run `52485333534`, job `162372110991`, failed during pytest collection when the console-script invocation `pytest -q` could not import root-level namespace packages `tools` and `scripts`. Both target modules exist in the repository. This is an import-path configuration defect, not a Module 13 assertion failure.
- **Repair hypothesis:** Set pytest's explicit repository root `pythonpath = ["."]` in `[tool.pytest.ini_options]`, and add a regression test importing the exact modules named by the failing collection trace.
- **Additional cleanup:** Remove the duplicated identical `EVENT_SCOPE_IDS` assignment; retain one authoritative mapping and the existing catalog equality validator.
- **Implementation:** `pyproject.toml`, `src/imia/tect_event_lifecycle.py`, and `tests/test_repository_import_path.py` updated. This is IMPLEMENTED only; exact-head CI is PENDING.
- **Independent reproduction:** NOT PERFORMED. **Formal refinement:** NOT PROVED. **Scientific claim:** none.
- **Governance:** Keep PR draft and unmerged until exact-head focused and full-suite workflows complete and their logs are inspected. Preserve the failed run above as negative evidence.


## PR #1045 — Module 14.5 replay runner repair follow-up (2026-12-29)

- **Repository/branch:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture` / `feat/module-14-5-independent-replay-execution`.
- **Repair head:** `16c4fed21d16f184f5fa3b857dd4a77edb3e4e4e` at this update.
- **Initial failure:** test helper argument collision prevented invalid source revision validation from running; exact-head predecessor CI recorded the same failure in the registry test job and full M51 pytest suite.
- **Root cause and repair:** merged helper defaults and overrides into one mapping; classify POSIX file-size-limit signal as `OUTPUT_LIMIT_EXCEEDED`; make receipt fingerprints stable across timing variance; include replay files in PR and push workflow path filters.
- **Failed approach:** accepting `EXIT_NONZERO` as equivalent to `OUTPUT_LIMIT_EXCEEDED` was rejected because it obscured event classification.
- **Verification status:** predecessor Rust assurance passed; predecessor Python registry and full-suite jobs failed. Repaired-head hosted workflows were queued/in progress at the time of this entry. Focused tests, lint, full suite, independent reproduction, and exact-head CI remain PENDING until actual results are observed.
- **Governance:** no evidence promotion, claim transition, theorem conclusion, or Module 14.5 completion is authorized by this repair alone.
- **New engineering rules:** test helper overrides must reach the system under test; resource-limit terminations require explicit event mapping; retry identity must ignore non-semantic runtime duration but preserve semantic result fields.


### Additional repair finding — output cap boundary

A hosted regression showed that a POSIX file-size limit can leave the captured stream exactly at the cap and make Python exit with a buffered-write failure rather than a negative SIGXFSZ return code. The signal-only detection was insufficient. The corrected policy treats reaching the configured cap as an output-limit event, deliberately preferring conservative classification over a false successful or generic failure disposition. Intermediate hosted result: 99 passed, 1 failed. Exact-head rerun remains pending.


## 2026-12-29 — Universal Eventuality Register integrity repair

PR #1045, branch `feat/module-14-5-independent-replay-execution`. At the documentation update, source head was `7c69631ed36adf7ead1a120cb94a2fd15d3342ed`.

Implemented hardened validation of canonical and universal event registers using Draft 2020-12 JSON Schema; schema meta-validation; catalog schema/reference linkage; ordered unique E001–E160 identities; canonical field equality; dependency reference integrity; and fail-closed mapping/coverage promotion rules. Added coverage regressions for unsupported PASS promotion and incomplete VERIFIED state. Reconciled documented authority boundaries for Module 13 local events, event occurrence records, research traceability, and the universal registry.

Baseline register disposition: 160 identified events, 20 PARTIALLY_MAPPED, 140 UNMAPPED, 0 VERIFIED, 0/960 PASS coverage cells, 160 TGA assessments NOT_ASSESSED. This is inventory metadata, not a claim of exhaustive event discovery or proof that no implementations exist elsewhere. Exact-head CI is pending/in progress; no independent reproduction or formal proof is claimed. Remaining event-specific implementation and assurance obligations remain open.


## 2026-12-29 — Module 12 curriculum reconciliation

- Added `research/p-vs-np/eventuality/MODULE_12_REGISTRY_RUNTIME_ASSURANCE_VERIFIED_RECOVERY.md` as the consolidated Module 12 specification and evidence-scoped status record.
- Reconciled PR #1021 as merged registry foundation while preserving its explicit verification caveat; merge status is not treated as exact-head CI evidence.
- Incorporated PR #1045 schema/validator hardening and the follow-up root `$schema` contract repair at `9643ee541200df1afe6a4ccb660497ab9cce4427`.
- At last inspection, the corrected Universal Eventuality Registry and Rust assurance jobs were in progress. Push-triggered `ci.yml` and `curriculum-evidence.yml` runs reported failure with empty job listings; root cause UNKNOWN. No pass is claimed for those workflows.
- Retained the inventory disposition: 160 canonical events, 20 partially mapped, 140 unmapped, 0 verified, 0/960 PASS cells, and 160 TGA assessments NOT_ASSESSED.
- Independent clean-room reproduction: NOT PERFORMED. Formal lifecycle refinement: NOT PROVED. Module 12 remains IN PROGRESS.
- Next action: complete exact-head CI inspection, then finish E001–E020 durable event evidence, CampaignEvidenceRegistry resolution, TECT-X authorization, and recovery fault injection before expanding coverage.


### Module 12 / PR #1045 — observed registry workflow failure and replay lint repair

- **Observed workflow:** Universal Eventuality Registry run `52496448230`, PR merge ref `68f9c09ecca1e33416e0054d3ba9cb28f591e30a` (built from branch repair commit `9643ee541200df1afe6a4ccb660497ab9cce4427`).
- **Registry contract:** schema installation and canonical registry validation PASSED; the validator reported 160 IDs and no fabricated handler mappings. The subsequent Python package/test step ran 103 tests and 5 subtests successfully, then Ruff failed on import ordering and imports of `Mapping`/`Sequence` from `typing` instead of `collections.abc`.
- **Rust assurance:** PASS on that workflow run: formatting, whitespace, compile, unit tests, Clippy, CNF runtime compile/tests, ResearchEventStore CLI smoke and CNF lint.
- **Root cause:** pre-existing replay runner import style did not satisfy the repository Ruff rules. This was not a registry schema failure; the schema repair itself passed.
- **Repair:** commit `39047f7869157f627cd7dba6167c97667c69ab3d` updates import ordering and uses `collections.abc.Mapping/Sequence`. The repair is IMPLEMENTED; a new exact-head workflow result has not yet been observed.
- **Other workflow status:** push-triggered `ci.yml` and `curriculum-evidence.yml` at the prior branch SHA reported failure with empty job listings; cause remains UNKNOWN. Do not classify these as passing or assign an unobserved cause.
- **Current branch head at this entry:** `39047f7869157f627cd7dba6167c97667c69ab3d` before this continuity-only commit. The later documentation commit changes the head again; no workflow is claimed for that documentation head.
- **Independent reproduction:** NOT PERFORMED. **Formal proof:** NOT PERFORMED. Module 12 remains IN PROGRESS.


## 2026-12-29 — PR #1058 / Module 14.13 executable implementation increment

- **Work item:** Durable Approval Projection Reconciliation, Quarantine & Recovery.
- **Baseline:** `main` SHA `016637ea63fbebd8063c80a0e1db9968b7103a15`.
- **Implementation branch:** `feat/module-14-13-durable-approval-reconciliation`; PR #1058 remains draft and unmerged.
- **Observed root cause:** SQLite can commit the one-time consumption receipt, then a fault can occur before `ApprovalRegistry.consume` updates the in-memory `_status`. The live registry may continue to report `ISSUED`; the durable guard still prevents reuse, but the projection is stale and lacks an explicit reconciliation disposition.
- **Repair:** Added a process-local reconciliation overlay and `reconcile_durable_projection`, using the guard's integrity-checked `verified_lookup`. Consume preflights the durable receipt; guard denials trigger a verified reread; restore reconciles records when a durable guard is supplied. The overlay is kept out of signed audit history and recovery snapshots. Reconciliation never fabricates a consume event or treats read failure as absence.
- **Adversarial regression cases authored:** same-process post-commit interruption; repeated reconciliation/idempotency; no audit mutation; recovery snapshot separation; failed verified read; receipt digest conflict; malformed receipt; verified absence.
- **Exact head when authored:** `9e6a919e61c9dceadb00007bdaeb30fd0a302c49`. A subsequent documentation/workflow commit may change the current head; always re-check.
- **Verification:** NOT RUN / NOT OBSERVED. GitHub Actions API returned zero workflow runs and zero check runs for this exact SHA. Local clone/test execution was blocked by DNS resolution failure for github.com. No pytest, Ruff, full-suite, or independent reproduction PASS is claimed.
- **Residual gaps:** execute focused tests and Ruff; inspect every exact-head CI job; expand concurrency/process race and crash-boundary matrix; independent clean-checkout reproduction; formal refinement proof; six-dimensional eventuality coverage measurement.
- **Governance:** PR remains draft/unmerged. Module 14.13 is IMPLEMENTED, VERIFICATION PENDING, and NOT ACCEPTED. No scientific or P-vs-NP conclusion is claimed.


### PR #1058 — first exact-head Module 14.13 CI evidence

At SHA `a0dd37026419e223a4c8ac8ddbdabb8e0b321c0a`, hosted workflow `Module 14.13 durable approval reconciliation` run `52514407501` completed. The pytest step passed with **20 passed** across `test_durable_approval_registry_integration.py` and `test_approval_registry_recovery.py`. The Ruff step failed only on I001 in the pre-existing, unchanged `tests/test_approval_registry_recovery.py`. The implementation/test step itself passed. A workflow-only correction narrows Ruff to changed files; rerun on the new exact head is required. Do not report the workflow as fully green.


### PR #1058 — restore-path guard preservation correction

A second review of the registry restore APIs found that `restore_verified_snapshot` did not pass the existing instance's `durable_consumption_guard` into `from_recovery_snapshot`. This could discard the durable single-use authority during instance-based restore. The method now forwards the configured guard, and `test_instance_restore_preserves_guard_and_reconciles_committed_receipt` covers the committed-receipt case. Implementation commit: `27e2b589e8749c4bc858506dd976cd041df61341`. Test and exact-head CI status: PENDING; no pass is claimed for this new test yet.


### PR #1058 — sticky quarantine and restore authority follow-up

- Added sticky quarantine semantics: once a contradictory durable receipt observation is classified, later absence cannot clear the quarantine in the same live registry instance.
- Added explicit contradiction classification for signed consumption history or a CONSUMED local projection when the durable receipt is absent.
- Added regression tests for receipt disappearance and signed consumption without a durable receipt.
- Preserved the instance restore path's configured durable guard and added its restore regression.
- Source/test head for this increment: `47491cf428df77ab6237a63c9429c3bab76cc931`.
- Prior SHA `e09411c9c25b02960281f268a5bbff0c38a2afed` had a green focused workflow (pytest and Ruff); it predates these two adversarial cases and the restore-path test. New exact-head workflow runs for this increment were queued at inspection; no PASS is claimed yet.
- General `ci.yml` and `curriculum-evidence.yml` also reported workflow-level failures with empty job lists at this SHA; cause UNKNOWN. These are not attributed to Module 14.13.


### PR #1058 — exact-head focused verification and Ruff repair

- **Exact verified source head:** `c80bd9aedec00e0f18079b1d9383e916c08fcf7e`.
- **Root cause:** the new spawn-based process-race worker used a broad exception handler. Exact-head run `52517023932` passed all 26 focused pytest cases but Ruff failed with BLE001 at `tests/test_durable_approval_registry_integration.py:428`.
- **Repair sequence:** `b0e1c4e7a0a32d3f874aa40fa8368e783ca9e665` narrowed the handler to `Exception`; Ruff also flags broad `Exception`, so `c80bd9aedec00e0f18079b1d9383e916c08fcf7e` added an inline BLE001 suppression with rationale: the worker reports child-process failures to the parent queue so diagnostics are not lost.
- **Exact-head focused workflow:** run `52517497126` completed **SUCCESS** on SHA `c80bd9aedec00e0f18079b1d9383e916c08fcf7e`. Both pytest and Ruff steps passed. Pytest output showed 26 passing tests across `test_durable_approval_registry_integration.py` and `test_approval_registry_recovery.py`; Ruff reported `All checks passed!`.
- **Other workflows:** `ci.yml` run `52517494889` and `curriculum-evidence.yml` run `52517493391` completed as workflow-level failures with zero jobs exposed by the Jobs API. Their cause is UNKNOWN; no source defect or pass is inferred from these records.
- **Remaining gates:** full-repository CI root cause and exact-head coverage; independent clean-checkout reproduction; process-kill/crash-interleaving tests; formal refinement proof; six-dimensional eventuality coverage measurement and human review.
- **Governance:** PR #1058 remains draft and unmerged. Module 14.13 is IMPLEMENTED; FOCUSED VERIFICATION PASS; ACCEPTANCE NOT YET ESTABLISHED. No scientific or P-vs-NP conclusion is claimed.


## PR #1070 — R25 one-step RAT satisfiability-preservation proof repair

- **Work item:** PR #1070, `R25: prove one-step RAT addition preserves satisfiability`; branch `research/r25-rat-preservation-proof`.
- **Initial head:** `33b67e12cfc9aa647c804975b44e1e3f0e944301`.
- **Observed baseline:** the exact PR head was open and the Lean formal build failed in `IMIA/Complexity/DRATRATSoundness.lean`. The three compiler diagnostics were: (1) unresolved Boolean polarity disjunction in `same_var_literal_eq_or_negate`; (2) Boolean filter inequality not converted to propositional inequality; (3) complement non-membership applied to an equality rather than the original clause-membership witness. Rust contract and Python adapter jobs passed in the observed three-language run; those results do not validate the Lean theorem.
- **Repair:** commit `3b6bfa4246efff649f141e8f0dc258d1519818ca` explicitly case-splits the Boolean polarities after substituting the equal variable IDs, converts the filtered Boolean inequality with `simpa`, and derives the non-opposing contradiction by substituting the witness and applying complement non-membership to its original clause-membership proof.
- **Scope:** the theorem remains a one-step abstract RAT addition preservation result, assuming the repository's existing RAT/RUP definitions and RUP entailment theorem. It is not a DRAT trace soundness theorem, parser-to-Lean refinement theorem, independent Rust/C++ proof, or P-vs-NP result.
- **Verification:** implementation is committed and source was re-fetched from the branch. At the time of this entry, GitHub returned no workflow runs and no combined status contexts for the repair commit. Therefore exact-head Lean compilation, `#print axioms` audit, full regression suite, adversarial fixtures, and independent clean-checkout reproduction are **PENDING / NOT OBSERVED**. No successful proof build is claimed.
- **Governance:** PR was returned to draft while exact-head verification remains outstanding. Preserve the prior failed build as negative evidence; do not promote the theorem to accepted or reproduced.
- **Residual eventualities:** duplicate pivot literals; both pivot polarities in one candidate or database clause; empty residual resolvents; duplicate clauses; non-opposing clauses with only pivot-variable witnesses; malformed or stale build evidence; dependency/toolchain drift; exact-head replay; axiom audit; independent reproduction.
- **Curriculum:** R25 RAT preservation repair cycle recorded; Module status **IMPLEMENTED, VERIFICATION PENDING, NOT ACCEPTED**. Add test and reproduction results only when exact artifacts are available. No P-vs-NP conclusion is claimed.


### PR #1070 — exact-head Lean retry exposed a remaining substitution defect

- **Observed exact-head run:** three-language assurance run `52549595298` on prior PR head `8dab14c311536f7030c906023615370aca8ad35b`; `lean-formal` job `162588156240` FAILED. Its retained diagnostic artifact is `18154799746`.
- **Exact compiler diagnostic:** `IMIA/Complexity/DRATRATSoundness.lean:75:6: Tactic subst failed: did not find equation for eliminating 'pivotVar'`. The previous repair's `subst pivotVar` assumption was invalid because the structure projection equality had not been reduced to the constructor field equality. This supersedes the earlier assumption that the three proof defects had all been resolved.
- **Other observed jobs in the same three-language workflow:** Python adapter PASS; Rust contract PASS; assurance integration SKIPPED because the Lean prerequisite failed. These do not validate the Lean theorem.
- **Correction committed:** `172ae2fd66eb9c2cf8724cbd63eddc0f88d53fcd` changes the proof to `change literalVar = pivotVar at hvar; cases hvar` before splitting the Boolean polarities.
- **Current exact-head status at this entry:** no workflow run has yet been returned for `172ae2fd66eb9c2cf8724cbd63eddc0f88d53fcd`; exact-head Lean build remains PENDING / NOT OBSERVED. The previous failed run is retained as negative evidence.
- **Curriculum:** R25 Module remains IMPLEMENTED, VERIFICATION PENDING, NOT ACCEPTED. Next required action is inspect the new exact-head Lean diagnostics, then perform the axiom audit and adversarial proof cases. No independent reproduction or P-vs-NP conclusion is claimed.


## R25-16 — finite abstract DRAT sequence preservation

- **Work item:** finite composition of the existing abstract RUP-addition, RAT-addition, and single-occurrence deletion satisfiability-preservation results.
- **Implementation:** added `formal/lean/IMIA/Complexity/DRATSequenceSoundness.lean` with `DRATStep`, `DRATSequence`, `dratStep_preserves_satisfiability`, and `dratSequence_preserves_satisfiability`; imported it from the aggregate `IMIA.lean`.
- **Axiom audit hook:** the module includes `#print axioms dratSequence_preserves_satisfiability` so the Lean build log records the theorem's dependency audit.
- **Exact implementation commits:** `9c7551da56d31744e5486938be997b62781dfd73` (new module), `500566bdc9359a70426cbf9e932b9c5849fc7f9a` (aggregate import).
- **Scope:** this is a finite sequence theorem over the repository's abstract transition relation. It does not prove byte-level DRAT parser correctness, conformance to every external DRAT dialect, checker refinement, or P-vs-NP.
- **Verification:** hosted Lean build and axiom output are pending. No compilation, axiom-freedom, adversarial fixture, or independent reproduction PASS is claimed at implementation time.
- **Residual eventualities:** verify Lean elaboration and induction; inspect exact `#print axioms` output; test empty sequence, RUP-only, RAT-only, deletion-only, mixed sequence, duplicate clause deletion, and invalid deletion rejection; independent clean-checkout reproduction; parser/checker refinement.
- **Governance:** IMPLEMENTED; VERIFICATION PENDING; NOT ACCEPTED. Preserve exact-head CI evidence before promotion.


### PR #1074 — R25-16 exact-head Lean parser repair and theorem axiom audit

- **Observed baseline head:** 5ad4fb3bfeccf45f67fe80389fc305f418270166.
- **Initial implementation:** added the abstract finite DRAT transition relation and inductive sequence preservation theorem, plus the aggregate import. This models only RUP additions, RAT additions, and deletion of one clause occurrence.
- **Exact-head failure evidence:** three-language assurance run 52555854515, Lean job 162609962970, failed at DRATSequenceSoundness.lean:68:56: unexpected token '#print'; expected 'lemma'. The full formal-library build independently failed with the same diagnostic in canonical-coefficients run 52555854820, job 162609964240. The Rust contract and Python adapter jobs in run 52555854515 passed; assurance integration was skipped. These passes do not validate the Lean theorem.
- **Root cause:** a module-level diagnostic command was placed inside the theorem source at a position where the Lean parser expected a declaration. The axiom audit was coupled to the library source rather than a dedicated audit entry point.
- **Correction:** removed the #print axioms command from DRATSequenceSoundness.lean; added formal/lean/IMIA/Complexity/DRATAxiomAudit.lean to import the theorem and print the fully qualified step and sequence theorem axiom inventories; updated .github/workflows/three-language-assurance.yml to run and retain the audit output as a separate artifact.
- **Repair commits:** 16bd657b4fc9f18fc642f4d5c7ca8b42bc540155 (source parser repair); b84f88d52d378026e383ccb7b0b28b0c47d9b704 (dedicated audit); a1b27d5d99fdc2f04f260bdf9bba72f85d0d62ec (CI audit step and retained artifact).
- **Current verification state at entry:** implementation commits are present; exact-head Lean build and the new audit are pending. The two failed runs remain negative evidence. No proof compilation, axiom-freedom, adversarial fixture, independent reproduction, or acceptance PASS is claimed.
- **Residual eventualities:** inspect next exact-head Lean diagnostics; validate the #print axioms output for both declarations; test empty, RUP-only, RAT-only, deletion-only, mixed sequences, duplicate clause occurrences, and invalid deletion rejection; clean-checkout reproduction; establish parser/format/checker refinement separately.
- **Governance:** IMPLEMENTED; EXACT-HEAD VERIFICATION PENDING; NOT ACCEPTED. No byte-level DRAT conformance, Rust/C++ refinement, or P-vs-NP conclusion is claimed.


### PR #1076 — R25-16 typed incremental DRAT decoder and rustfmt repair

- **Repository / branch:** tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture / research/r25-typed-drat-record-decoder.
- **Initial PR head:** 9443b892a1d4d920e1660c2f3b639bbf3a8d7bad.
- **Repair head:** 6fee3c7a9932dd9ec2250495592e452c5cb5d350.
- **Initial structural increment:** exposed typed `DratRecordKind` / `DratRecord`, shared tokenization, incremental record decoding, and syntax-only full-stream decoding; refactored the executable checker to use the shared decoder; added parser-boundary regression tests and updated R25-16 bridge/matrix documentation.
- **Exact-head failure evidence:** DRAT assurance run 52559880065, job 162624383361, failed at Rust formatting. Rust CNF companion run 52559880264, job 162623986780, failed at the same formatting gate. Lean-generated CNF bridge run 52559880124, job 162623986186, successfully built the Lean fixture exporter and emitted `IMIA-CNF-FIXTURES-V1`, then failed at the same `cargo fmt --check` gate before its Rust tests/Clippy/fixture-validation commands could execute.
- **Root cause:** two rustfmt-only layout differences in `rust/imia-cnf/src/drat.rs`: the missing-zero-terminator error formatting and the multiline typed-decoder test invocation. The workflow commands are sequential; formatting failure prevented downstream tests from running.
- **Correction:** applied the exact formatting changes reported by rustfmt; no parser semantics, acceptance rules, or test expectations were changed. Repair commit: 6fee3c7a9932dd9ec2250495592e452c5cb5d350.
- **Other exact-head workflow observations at initial PR head:** C++ CNF witness verifier, Rust/C++ SAT witness differential, E14 Lean kernel axiom fixture, canonical polynomial coefficients, E19 independent DRAT reproduction, M51 ResearchOS assurance, Lean identity obligation, C++17 independent text-DRAT checker, real Lean replay integration, M51 equivalence checks, universal eventuality registry, E14 dependency exporter, independent SageMath reference, and polynomial representation equivalence completed successfully. DRAT assurance, Rust CNF companion, and Lean-generated CNF bridge failed as detailed above. These passing workflows do not replace the blocked Rust tests or establish parser refinement.
- **Current verification:** after the rustfmt repair, exact-head workflow query initially returned no new runs. Exact-head formatting, Rust tests, Clippy, DRAT-trim differential tests, and Lean fixture validation are therefore PENDING / NOT OBSERVED on the repair head.
- **Residual eventualities:** test empty proof and empty clause boundaries; token and record truncation; malformed numeric tokens; i64 minimum; usize/variable-count boundaries; comments and CRLF; duplicate and tautological literals; multi-record/multiline streams; terminal-empty suffix policy; deletion record boundaries; confirm decoder/checker behavioral equivalence. Add byte fixtures and formal decoder correspondence only as a separate proof increment.
- **Scope and governance:** this PR implements a typed Rust syntax-decoding boundary only. It does not prove Lean correspondence, CNF byte decoding, RUP/RAT soundness, full DRAT conformance, or P-vs-NP. Status: IMPLEMENTED; prior exact-head tests BLOCKED by formatting; repair-head verification PENDING; NOT ACCEPTED. Independent reproduction not performed.


### PR #1076 — exact-head decoder verification results

- **Source/tested PR head:** cdab8ac72a18fd4518838fbd1df557f4380abe90. This head includes the rustfmt-only repair and the preceding continuity-register entry; the executable source was unchanged after repair commit 6fee3c7a9932dd9ec2250495592e452c5cb5d350.
- **Rust CNF companion:** run 52561303340, job 162628958865 — PASS. Formatting, all-target Rust tests, and Clippy with warnings denied completed successfully.
- **DRAT assurance:** run 52561303507, job 162629199421 — PASS. Rust formatting, 154 library tests (154 passed, 0 failed), Clippy with warnings denied, pinned DRAT-trim build at commit 2e3b2dc0ecf938addbd779d42877b6ed69d9a985, deletion semantics differential checks, exact-commit evidence manifest generation, and artifact upload all completed successfully. Retained artifact ID: 18162935242.
- **Lean-to-Rust CNF fixture bridge:** run 52561303432, job 162628958991 — Lean fixture exporter build PASS and emitted fixtures; Rust fixture validation was IN PROGRESS at last observation. Do not count the bridge as complete until its job concludes.
- **Fresh-hosted-runner E19 reproduction:** run 52561303490, job 162628959541 — PASS for the existing E17/E18 corpora, independent Rust/C++ builds, pinned DRAT-trim verification, adversarial evidence-validator self-test, and manifest validation. This is a hosted workflow reproduction, not a separate human/organization reproduction of the new public decoder API.
- **Other relevant checks completed successfully:** Rust/C++ SAT witness differential run 52561303363; C++ CNF verifier run 52561303323; C++17 text-DRAT checker run 52561303384 (strict build, unit/adversarial fixtures, Rust differential, pinned-reference differential, deterministic profile corpus, sanitizers, Rust regression suite); universal eventuality registry run 52561303653. Several broader Lean build/replay workflows remained in progress at last observation.
- **Status:** Rust decoder formatting, 154-test suite, Clippy, and bounded pinned-reference differential are VERIFIED on the tested source head. Fresh-hosted-runner reproduction of the existing checker corpora is PASS. The Lean-generated fixture bridge and broader Lean workflows are PENDING. Independent external reproduction of the new decoder API and parser-to-Lean refinement remain NOT IMPLEMENTED / NOT PROVED. PR remains draft and is not accepted.

## 11. PR #1077 — IMIA Ω∞ standalone engineering-agent foundation

**Work item:** [PR #1077](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1077)  
**Branch:** `feat/omega-eventuality-engine-foundation`  
**Initial inspected head:** `13adcfc81c9cc3f5d69ae635d3ef995565cfde85`  
**Latest source head at this entry:** `f24731525a26f8962d924fed71d431e059269a2f`

### Observed failure and repair lineage

- Initial Standalone Agentic Engineering Agent run `52563469405`, job `162636499385`, failed at `cargo fmt --check`; Rust tests and Clippy were skipped.
- Source review found a compile-time defect in `tools/imia-engineering-agent/src/assurance.rs`: `append` received the event discriminator as `kind` but tested an undefined `event_type` identifier. Corrected both event-dispatch checks to use `kind` in commit `6a16502f89994800d077e47fa7fa8f180eed22de`.
- Full rustfmt corrections were applied to `assurance.rs` and `main.rs`; commits `c63fba59ffbee4bc0fb999f836bc0c02e8dd0b77` and `81e6e9c057e1ae8c4dc7fcdbdf18f183c3d68951`.
- On `81e6e9c057e1ae8c4dc7fcdbdf18f183c3d68951`, run `52564334227`, job `162639489998`: formatting PASS; Rust unit tests PASS (7 passed, 0 failed); Clippy FAIL due to `cloned_ref_to_slice_refs` in a test.
- Replaced the cloned one-element slice with `std::slice::from_ref(&e)` in `f24731525a26f8962d924fed71d431e059269a2f`.

### Implemented bounded capability

- Reuses the canonical 160-event universal eventuality registry and validates its identity, ordered unique IDs, mapping-status vocabulary, and six coverage dimensions.
- Adds local task initialization bound to starting Git HEAD, append-only JSONL events with sequence/predecessor/hash checks and fsync, evidence metadata bound to Git commit objects, and a TECT-X transition graph with evidence-category gates.
- Rechecks governance state, current HEAD, and evidence requirements while holding the append lock.
- Local task records are ignored by Git.

### Evidence and limits

- The current-head PR workflow for `f24731525a26f8962d924fed71d431e059269a2f` is run `52564680603`; it was queued when this entry was written. No exact-current-head PASS is asserted.
- Repository push workflows `52564673228` (`.github/workflows/ci.yml`) and `52564552069` (`.github/workflows/curriculum-evidence.yml`) reported failure with zero jobs returned by the job-list endpoint. Their cause is not established here; they are not evidence that Rust tests failed.
- The journal is hash-chain tamper-evident, not authenticated against a privileged filesystem attacker. A process crash may leave the create-new lock file behind; automatic stale-lock recovery is not implemented.
- Evidence references are pointers and are not independently fetched or validated by this controller. Human approval signatures are not authenticated. The task journal is not yet integrated with the authoritative ResearchEventStore or CampaignEvidenceRegistry.
- The 160-event catalog audit is inventory-structure validation, not proof of executable coverage, exhaustive eventuality enumeration, or implementation of all lifecycle responses.
- No independent verifier orchestration, autonomous patch worker, sandbox/resource isolation, formal Lean transition proof, or P-vs-NP mathematical result is established.

**Disposition:** implementation foundation present; formatting and unit tests verified on the preceding source head; Clippy repair committed but current-head rerun pending. PR remains open and draft. Continue with exact-head Rust CI, stale-lock/restart recovery design, strict evidence-payload decoding, and eventuality coverage mapped to executable tests before promotion.

### PR #1077 follow-up — Clippy repair formatting

- Follow-up formatting commit `d2c9908034ba1f87b9a5057b645327c51c95e674` reformats the `std::slice::from_ref` assertion introduced by the Clippy repair.
- This commit is present on the PR branch. No exact-head PR workflow result has yet been observed for this follow-up commit.
- The prior run `52564680603` on parent `f24731525a26f8962d924fed71d431e059269a2f` failed at formatting before tests; that result predates the formatting-only follow-up and is not a result for `d2c9908034ba1f87b9a5057b645327c51c95e674`.
- Status remains **FURTHER TESTING** pending exact-head formatting, unit tests, and Clippy.


### PR #1077 follow-up — workflow-failure triage

- Commit `f7e257ec84d790a010cc9091f9234500e99f7d45` adds `EXACT_HEAD_WORKFLOW_FAILED_NO_JOB_RECORDS` to the existing validation failure triage engine.
- Regression tests distinguish workflow-level failure without job records from a source-level CI job failure.
- The tests are committed but remain pending execution on the merged branch head.


## PR #1081 — R25-16 typed DRAT wire-contract repair and evidence hardening

**Target:** [PR #1081](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1081)  
**Branch:** research/r25-16-rust-lean-wire-contract  
**Initial PR #1081 baseline inspected:** 59c699edc995b9bb0764c2d62c67c0b5d6aa0ff6.  
**Final tested PR head:** 4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424.  
**Merge commit:** cfd84255f57a7b9a02ea0bf43883e286f90a8892 (GitHub reports PR #1081 merged; main now points to this merge commit).  
**Implementation lineage:** aa1ad66332352e1094545bb7de9c46795e26cb5b → 23141896e4452aaadf386bbe656a789b34172ead → d916781b4c2b3317192371d75a0108834ac30879 → ca6c52a54776759e9740c20866ab05e16f5109a5 → dc8131a15dcd14d2a9903bc3a79ddac8c96c5599 → 4fb6446b2d6d7c0afee4b3df5c5a100a539b28b9 → 4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424.

### Failure diagnosis and repair

- First retry corrected literal backslash-plus-n fixtures to actual newline bytes. Exact-head CI then exposed one additional rustfmt-only layout defect in record_wire_output_preserves_literal_order_and_source_line. The second repair corrected that line without changing production DRAT parsing or validation.
- The original #978 distinction is preserved: the reported absent-clause deletion and multiline-record failures were caused by defective test fixtures; literal-range validation remained strict.
- Added a JSON Schema validator for the typed-record wire schema. It validates the Draft 2020-12 schema, accepts valid Add/Delete/empty-clause examples, and rejects six malformed examples: zero literal, unknown operation, missing field, invalid line, extra field, and wrong literal type.
- Hardened the DRAT assurance manifest to distinguish the exact PR head from GitHub's synthetic workflow event SHA. The final manifest records PR number, branch, base SHA, workflow run/attempt, toolchain versions, source/test/schema hashes, input and evidence-file hashes, reference identity, and individual step outcomes.
- The first manifest-hardening attempt exposed an escaping error in GitHub expressions; dc8131a corrected it. The final exact-head manifest confirms tested_commit_sha=4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424 and separately records workflow_event_sha=6f447b292e6ea390f6547139c77d95ac342dbc01.
- Positive and negative literal-range checks remain strict. No production validator was weakened.

### Final exact-head verification

All listed results below are bound to PR head 4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424 unless explicitly identified otherwise.

- **DRAT assurance:** run 52573123787, job 162670678741 — SUCCESS. Schema validation, Rust formatting, 154 library tests, Clippy with warnings denied, pinned reference build, and deletion/absent-deletion differential fixtures all passed. Manifest final_status=PASS. Artifact 18166632004; SHA-256 digest sha256:88b448bdd74970bb62e23dfe7a21b47e2065bfe20accb091803137602b20f02d.
- **Rust CNF companion:** run 52573123926, job 162670144883 — SUCCESS. Formatting, 154 library tests, 4 typed-record integration tests, 4 semantic-property tests, 5 CLI tests, report tests, and Clippy passed.
- **Lean-to-Rust fixture bridge:** run 52573123742, job 162670143804 — SUCCESS. Pinned Lean fixture exporter built and Rust accepted the generated fixtures. This is a cross-language fixture test, not a parser-refinement theorem.
- **C++17 independent DRAT checker:** run 52573124004 — both strict-build/differential job 162670145099 and sanitizer job 162670145610 SUCCESS. C++17 strict build, unit/adversarial fixtures, Rust differential, pinned DRAT-trim differential, deterministic profile corpus, AddressSanitizer/UBSan fixtures, and Rust regression suite passed. E17: 8 cases, zero failures. E18: 15 cases, zero failures. Pinned DRAT-trim source commit 2e3b2dc0ecf938addbd779d42877b6ed69d9a985; binary SHA-256 0d87ba41f2bbb8ab6901a7d8067e18d3e4cbd6dcaf49f4d3e52aa35464ca33f2. Artifact 18167212076; digest sha256:7c0c5e786ac599f90a63190a53b67eda251e206214315beaa9f42142a9fb7069.
- **Fresh-hosted-runner E19 reproduction:** run 52573123757, job 162670143484 — SUCCESS. The runner checked out exact target 4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424, independently rebuilt Rust and C++17 checkers, fetched and verified the pinned DRAT-trim source, and reproduced E17 (8), E18 (15), E22 (192), E23 (128), E24 (9), and four R25 probes with zero failures. Artifact 18166881395; digest sha256:ad907ff2f02eab260d6071811ad72b76d63cb8a9cf4e8d7363d655561dfabed7.
- **Universal eventuality registry:** run 52573123673 — both Rust assurance and registry-contract jobs SUCCESS.
- **Additional exact-head workflows:** Rust/C++ SAT witness differential (52573123754), C++ CNF witness verifier (52573124044), E14 Lean kernel axiom fixture (52573123803), E14 dependency exporter smoke (52573123689), Lean identity obligation (52573123763), real Lean replay integration (52573123685), polynomial representation equivalence (52573123793), canonical polynomial coefficients (52573124302), M51 equivalence (52573123826), M51 ResearchOS assurance (52573123776), and independent SageMath reference (52573123823) all completed successfully.

### Evidence boundary and curriculum

- The final DRAT manifest and uploaded artifact were downloaded and inspected. It contains the exact tested head, base SHA, run ID, source/test/schema hashes, toolchain versions, input hashes, evidence-file hashes, step outcomes, and limitations. It records PASS.
- DRAT-trim's two targeted deletion fixtures agreed with IMIA on acceptance. The absent unit deletion was counted as absent by IMIA and ignored by the pinned reference profile; the present unit deletion was ignored under the pinned profile. This is bounded fixture evidence, not proof of all deletion semantics.
- The fresh-hosted-runner E19 result is independent environment reproduction of finite corpora, not independent implementation review or formal proof.
- The Lean fixture bridge passed, but exact byte parsing, Rust data structures, database transitions, RUP/RAT acceptance, deletion transitions, and terminal-refutation behavior have not been proved to refine the Lean model. The existing typed-record semantic transition theorem is conditional on already-typed records.
- DRAT-01 — Test Fixture Integrity and Literal-Range Validation: **PARTIAL / IN PROGRESS**. The two fixture defects, strict validator, corrected newline bytes, formatting regression, schema checks, and exact-head CI are recorded. Do not mark the broader module complete while parser refinement and full semantic assurance remain open.
- DRAT-02 parser assurance, DRAT-03 RUP verification, DRAT-04 RAT verification, DRAT-05 deletion semantics, DRAT-06 Rust-to-Lean correspondence, DRAT-07 independent proof checking, and DRAT-08 adversarial/resource-boundary verification remain separate workstreams. The finite corpus does not complete them.
- No complete DRAT soundness theorem, full Rust-to-Lean refinement, unrestricted DRAT conformance, or P-versus-NP result is claimed.

**Governance:** PR #1081 is merged at cfd84255f57a7b9a02ea0bf43883e286f90a8892. The merge is recorded from GitHub PR metadata; this assistant did not invoke a merge action. The final PR-head checks passed. ResearchOS/TECT-X status for the scoped wire-contract increment is SUPPORTED and REPRODUCED on finite tests; it is not VALIDATED/STABLE/ASSURED as a general DRAT checker.

### Newly discovered semantic gap

Inspection of E19 per-checker outcomes found that the passing E18 profile encoded a contract-inconsistent divergence: for a well-formed record after the terminal empty clause, DRAT-trim and C++ accepted while Rust rejected; for malformed trailing bytes, DRAT-trim and Rust rejected while C++ accepted. The strict IMIA profile requires post-empty semantic effects to be ignored while still validating complete suffix syntax. New exact-head testing exposed an additional reference limitation: pinned DRAT-trim accepts an unterminated numeric suffix after the terminal empty clause, while Rust and C++ reject it. Therefore, the pinned reference is not a complete oracle for the stricter suffix-syntax rule. Aggregate profile PASS must not be represented as three-way syntax conformance.

### Follow-up implementation

A new branch `fix/drat-terminal-suffix-syntax-v1` is based on merge commit `cfd84255f57a7b9a02ea0bf43883e286f90a8892`. It changes Rust and C++ to syntax-validate complete suffix records without evaluating additional RUP/RAT steps or mutating the database. The corrected E18 corpus requires all three checkers to accept a valid in-range suffix and reject a malformed nonnumeric suffix; it also preserves the observed unterminated-numeric-suffix divergence (pinned DRAT-trim accepts; Rust/C++ reject). Rust's higher-level adjudicated API continues to mark suffix-bearing traces inconclusive until the suffix policy is explicitly adjudicated. The event is recorded as R25-16-11 in `R25_EVENTUALITIES_MATRIX.md`.

**Follow-up exact-head CI and independent reproduction are pending.** Do not reuse PR #1081's evidence as proof for the follow-up branch.

### Post-merge workflow events

On merge commit `cfd84255f57a7b9a02ea0bf43883e286f90a8892`, push-triggered DRAT-related and companion workflows were started. The C++17 DRAT push workflow `52573905830` passed. The repository-wide CI workflow `52573898989` and curriculum evidence intake workflow `52573901029` reported `failure` with zero jobs returned by the GitHub jobs endpoint; no job logs were available, so their cause is unclassified and they must not be represented as source-level test failures or passes. Other merge-commit companion workflows were still running at the time of inspection.

**Governance:** PR #1081's scoped exact-head gates are SUPPORTED/REPRODUCED for their finite test corpora. Overall DRAT assurance remains FURTHER TESTING because formal byte-parser refinement, dedicated DRAT axiom audit, broad parser/semantic conformance, and the new terminal-suffix correction remain open. No general DRAT soundness, full implementation equivalence, or P-vs-NP result is claimed.


### Follow-up PR #1084 — E22 stale-oracle correction

- PR: \`https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1084\`
- Follow-up base: PR #1081 merge commit \`cfd84255f57a7b9a02ea0bf43883e286f90a8892\`.
- The post-terminal syntax policy is a distinct correction from the original defective newline fixture.
- E19 run \`52576688704\` at \`4ae3d11068a93c3f70abd4c81e4ec1d077464881\`: E18 profile corpus PASS (16/16); E22 fuzz reported 23/192 failures.
- Counterexample audit: all 23 were valid trailing-record family cases. The actual verdicts were Rust=accepted, C++17=accepted, DRAT-trim=accepted, while the stale expected map still required Rust=rejected. The implementation behavior matched the revised profile; the oracle did not.
- Preserved artifact: \`18166514356\`, SHA-256 \`7704b03cf176f7fa001f9fb9bb4c20f4d7b85df74796b326d323085a20e8e9f6\`.
- Correction: fuzz generator and test expectations now require all three checkers to accept syntactically valid post-terminal records. The raw DRAT-trim parser's permissive acceptance of a truncated numeric suffix remains a documented profile divergence; do not silently convert it to strict syntax conformance.
- A new exact-head E19 rerun was queued at \`4ba2e9f24a2889eafcdaf967bdd477a26089ff52\`, run \`52576872789\`. Current exact PR head at this entry is \`9804585432d31e349ffd34d8ed77b69198ac390b\` (after merging latest main and assigning stable R25 eventuality IDs). Latest E19 run \`52577982155\` and C++17 build/sanitizer run \`52577982067\` are queued; DRAT assurance run \`52577982180\` is pending with no job record yet. Rust CNF run \`52577982063\` and Lean bridge run \`52577982069\` are queued. Exact-head tests have not yet executed to completion. The E22 historical 23/192 count is an expected-oracle mismatch: all observed checker verdicts for those cases were ACCEPTED; the stale oracle incorrectly expected Rust rejection. The generator, unit tests, and R25-16-12 matrix entry now encode the corrected expected outcome. The previous artifact and digest remain immutable. Only runs whose target commit equals the current PR head may close these gates.
- Governance: \`FURTHER TESTING\`. No general DRAT soundness, complete reference equivalence, Rust-to-Lean parser refinement, or P-vs-NP conclusion is claimed.

## PR #1086 — Shared Rust/Python typed-record fixture and DRAT-01 curriculum continuation

- **Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`.
- **Base:** current main at `504f039d2182e481adfdf48fae6235adeba7109e), which includes the separately merged PR #1082 finalization of PR #1081's exact-head evidence. This branch was recreated from that updated main rather than overwriting the intervening documentation work.
- **Branch:** `research/r25-16-shared-wire-fixture-v2`.
- **Implementation:** add `rust/imia-cnf/tests/fixtures/drat_records.v1.json); assert Rust mixed-CRLF parser output serializes byte-for-byte to the fixture; make the Python Draft 2020-12 schema validator validate the same fixture while retaining six malformed negative examples.
- **Governance and curriculum:** append R25-21 for terminal workflow runs that fail before job creation; add DRAT-01 to the cumulative engineering curriculum; update the R25-16 byte/model bridge document with the exact trust boundary. Existing canonical E001–E160 catalog, ResearchEventStore, CampaignEvidenceRegistry, and TECT-X authorities are reused; no competing registry is created.
- **Prior evidence retained:** PR #1081 exact-head DRAT run `52573123787` passed its declared formatting, 154 Rust library tests, Clippy, schema validation, and pinned-reference build. The 8-case differential corpus retains one strict-profile/reference disagreement for post-terminal records; four deletion probes remain pending adjudication. Merge commit `cfd84255f57a7b9a02ea0bf43883e286f90a8892` had 13 successful check runs, while push runs `52573898989` and `52573901029` failed with zero jobs/no logs (cause UNKNOWN).
- **Latest branch commit:** `acee12fc6ae1effea487e8ae3d87fd287a37db57`.
- **Verification:** PR #1086 exact-head CI PENDING. No claim is made that the new shared-fixture tests have run until a hosted exact-head result is inspected.
- **Formal boundary:** the existing Lean typed-record transition theorem is conditional on already-typed records. JSON fixture parsing and Rust byte-to-Lean refinement remain NOT PROVED.
- **Governance:** UNDER REVIEW. No DRAT soundness, full profile conformance, or P-vs-NP claim is promoted.


### PR #1086 manifest audit correction — R25-22

- **First tested head:** `04e67e6a12f6fa73fe46578527b4e193c8c2d2c9`.
- **Observed:** DRAT assurance run `52576247078` passed formatting, 154 Rust library tests, Clippy, schema validation, pinned-reference build, and the targeted deletion/out-of-range/truncation fixtures. The artifact's input hashes recomputed successfully.
- **Manifest defect:** the generated `source_files` map hashed `drat.rs`, the Rust integration test, the JSON Schema, and the Python validator, but omitted the new shared fixture `rust/imia-cnf/tests/fixtures/drat_records.v1.json`. The run remains valid test evidence for its exact head, but its manifest is incomplete as a source inventory.
- **Repair:** add the shared fixture path to the workflow's `source_paths` list. This is a provenance-only workflow correction; no checker semantics or validator behavior changed.
- **R25-22:** recorded in the R25 eventuality matrix. The earlier manifest is not reused as complete provenance.
- **New head lineage:** workflow fix `92c62d4ee9de906dd52e113953ddafba4163c003` → matrix record `bd96275024e39904b314c77232d580b7a03370d6`. The current branch head is `bd96275024e39904b314c77232d580b7a03370d6`.
- **Verification:** all prior head evidence is stale for this new head. Exact-head DRAT assurance and E19 reruns must regenerate and inspect the manifest, including the shared fixture hash. Pending.
- **Governance:** UNDER REVIEW; R25-22 is source-repaired but not verified.


### DRAT manifest source-inventory expansion — second audit

- The first manifest correction at `92c62d4ee9de906dd52e113953ddafba4163c003` added the shared fixture hash, which independently matched `4febb6672700558e2c4a62dd043be3919ccb33a6ead74380fb4327e089482f0a`.
- A broader source-graph review found the fixed source list still omitted the workflow definition, crate manifest, Rust library/CLI and other crate modules, and the `assurance` path-dependency sources.
- The manifest generator now hashes every file under `rust/imia-cnf/src/**`, `rust/imia-cnf/tests/**`, and `assurance/src/**`, plus the DRAT workflow, Cargo manifests, schema, Python validator, and generated Cargo.lock when present. The manifest records the inventory roots explicitly.
- **Implementation commit:** `acfb7588e88eb8df47787a4983b12e02da2b902b`; inventory declaration commit `6eb20f185ba2aaeb84adbaf7b966f1f2b06b436e`; matrix update `e407e917274323528a97d0af649726da7d7afb50`.
- This second correction supersedes the narrower source-path fix for final evidence purposes. The `92c62d4` manifest remains incomplete as a full source-graph inventory, although its declared tests passed and its included fixture digest is correct.
- Current branch head after this record: pending final continuity update and exact-head CI; no manifest-completeness claim is promoted until the generated artifact contains the full dynamic inventory and its hashes are inspected.


- **Dependency artifact hardening:** the DRAT workflow now copies the Cargo-generated `rust/imia-cnf/Cargo.lock` into `drat-evidence/build-inputs/Cargo.lock` when present and records both source and archived SHA-256 values. This preserves the resolved dependency graph for replay. The exact-head artifact must confirm that the file exists and both hashes match.


### R25-23 — Dedicated DRAT gate now runs the shared wire integration target

The first PR #1086 DRAT assurance workflow ran `cargo test --lib`, so it did not itself execute the newly added `drat_record_wire_contract` integration-test target. The Rust CNF companion workflow did execute it (five tests passed), but the dedicated DRAT manifest did not record that gate. The workflow now runs `cargo test --test drat_record_wire_contract` explicitly and requires the `typed_record_wire_tests` outcome in its final-status calculation. This is implemented in `4fcab0e069931cdc4b2d7b869a948c9467105963`; exact-head CI and manifest inspection remain pending.

## PR #1083 — R25-16 typed DRAT wire-record representation bridge

**Target:** [PR #1083](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1083)  
**Branch:** `research/r25-16-wire-record-decoder`  
**Initial inspected head:** `09812ad107b375323078271bcd77c9775bb32d37`  
**Current exact-head workflow target:** `74fe25826b129163c9dfb5150b360018da89d4e6`  
**Base synchronized:** `504f039d2182e481adfdf48fae6235adeba7109e`

### Implementation and TGA findings

- Added `DRATWireRecordBridge.lean`, mapping already-decoded Add/Delete wire fields, ordered signed literals, and source-line provenance to `ConcreteDRATRecord` through order-preserving `List.mapM`; imported it from `formal/lean/IMIA.lean`.
- Tightened the JSON Schema to exclude zero and restrict literals to the signed-i64 interval accepted by Rust; added positive and negative boundary fixtures.
- TGA found the initial Lean function rejected zero but admitted arbitrary Lean `Int` values, including `i64::MIN` and signed overflow. It also accepted source line zero although the schema requires a minimum of one.
- Corrected the Lean decoder in `021e4044680b67c3aa46d254b00c5c16e4d942c5`: it rejects zero, `i64::MIN`, values outside the accepted signed-i64 interval, and source line zero. Added rejection/boundary theorem/examples.
- Updated the byte/model bridge documentation and eventualities matrix. DIMACS-specific variable-count validation remains a separate context-dependent obligation.
- Local schema validation PASS: schema valid; 4 positive fixtures accepted; 8 negative fixtures rejected.

### Merge conflict and synchronization

- Main advanced from original PR base `cfd84255f57a7b9a02ea0bf43883e286f90a8892` to `504f039d2182e481adfdf48fae6235adeba7109e`, including newer PR #1081 eventuality-matrix and continuity-register evidence.
- GitHub initially reported `mergeable_state=dirty`, `mergeable=false`; the conflict was in `research/p-vs-np/R25_EVENTUALITIES_MATRIX.md`.
- Resolved by retaining current main's completed PR #1081 evidence rows and appending the PR #1083 wire-representation section.
- Preserved main's continuity-register updates and created two-parent sync commit `408bc49ea770443b81cb5a5d57ceb06aa533ca87` (parents `3d0b70ffb9c8d07530d9c9d8dab737654e29db30` and `504f039d2182e481adfdf48fae6235adeba7109e`). Updated branch ref with non-force expected-SHA protection.
- Current compare at source head: `ahead_by=14`, `behind_by=0`, merge base `504f039d...`; GitHub reports `mergeable=true`. The PR remains draft/open; merge state `unstable` while checks are pending or failed.

### Exact-head verification on `74fe25826b129163c9dfb5150b360018da89d4e6`

**PASS**
- IMIA three-language Python adapter: run `52576008159`, job `162680240996`.
- IMIA three-language Rust contract: run `52576008159`, job `162680241568`.
- Real Lean replay integration: run `52576008295`, job `162680241771`, completed PASS — bounded six-campaign Lean certificate build and real Lean replay tests.

- C++17 independent text-DRAT checker: run `52576008220`.
- E19 independent DRAT reproduction: run `52576008253`; Rust/C++ builds, pinned DRAT-trim, bounded E17/E18 reproduction, adversarial validator, and final evidence-manifest validation passed.
- C++ CNF witness verifier: run `52576008395`.
- Lean identity obligation: run `52576008288`.
- Polynomial representation equivalence: run `52576008389`.
- M51 equivalence checks: run `52576008156`; log reports 2,545 passed, 40 skipped, 2 warnings, 35 subtests passed.
- M51 ResearchOS assurance: run `52576008271`.
- Independent SageMath Jordan-quiver reference: run `52576008245`.
- E14 Lean dependency exporter smoke: run `52576008230` (dependency/exporter target only; not evidence that the new DRAT wire module compiled).
- E14 Lean kernel axiom fixture: run `52576008172`.

**IN PROGRESS**
- Canonical polynomial coefficients run `52576008273`, job `162680241304`, completed PASS on this exact source head. Its log shows `lake build IMIA.PvsNP.SingleTapeFiniteWindowGlobalCircuitLayerSize` followed by `lake build IMIA`; because `IMIA.lean` imports `IMIA.Complexity.DRATWireRecordBridge`, this directly verifies the new wire module compiled in the aggregate formal library.
- IMIA three-language assurance run `52576008159`, job `162680241859`, completed PASS: formal-library build, RAT preservation forbidden-axiom audit, RAT semantic adversarial fixtures, DRAT sequence axiom audit, and diagnostics artifacts all passed. Its separate `assurance-integration` job `162683112665` remains QUEUED.

**WORKFLOW-LEVEL FAILURE / UNCLASSIFIED**
- Push runs `52575995063` (`ci.yml`) and `52575992317` (`curriculum-evidence.yml`) concluded failure; their job-list endpoints returned zero jobs. The latest documentation-only continuity tip also produced runs `52576801394` (`ci.yml`) and `52576803561` (`curriculum-evidence.yml`) with zero job records. Earlier push runs `52575210940`, `52575208622`, `52575475637`, `52575477931`, `52575673901`, `52575675980`, `52575897242`, and `52575894965` showed the same zero-job pattern.
- No job logs or step results are available for those zero-job runs. The cause is **UNCLASSIFIED / BLOCKED**, not a demonstrated source-code failure. Do not report CI as passed or as a code-step failure from these records.
- The local environment had no Lean/Lake installation; a public clone attempt was blocked by DNS. GitHub-hosted exact-head workflows are therefore the formal build evidence source.

### Assurance limits

- This bridge accepts already-decoded JSON fields. It does not parse JSON bytes or prove Rust serde/tokenizer correspondence.
- DIMACS variable-count checking, CNF byte-decoder soundness, database transition simulation from actual parser output, terminal-refutation correspondence, independent reproduction of this new representation API, and full DRAT conformance remain open.
- Schema validation is representation validation, not DRAT semantic validation. No P-vs-NP mathematical conclusion is established.

**Disposition:** merge conflict repaired; branch synchronized and GitHub reports mergeable. Source boundary correction implemented; local schema fixtures PASS; multiple exact-head Rust/C++/Lean-adjacent workflows PASS. Aggregate Lean library builds remain IN PROGRESS, and two push-triggered workflows remain UNCLASSIFIED due zero job records. Keep PR open and draft until aggregate formal checks and required workflows finish and the zero-job failure is diagnosed.

### Continuity note

This register update is documentation-only relative to exact-head source `74fe25826b129163c9dfb5150b360018da89d4e6`; it records the above run outcomes and does not alter the executable Lean bridge or schema.


## PR #1094 — Unified assurance integration repair cycle (UNDER REVIEW)

- **Branch:** `feat/unified-assurance-integration`.
- **Initial implementation head:** `c2f93b80674df1fa9f042e459bbc11517554db9f`.
- **Observed exact-head failure:** Universal Eventuality Registry run `52601035322`; registry-contract passed, but `rust-assurance` Clippy failed because `assurance/src/unified.rs` imported unused `BTreeSet`. The same run's compile and unit tests passed (40 library tests; 3 binary tests). This was a lint failure, not a test failure.
- **Repairs:** removed unused import; authorization expiry now fails at the expiry boundary; recovery actor is bound to the separately authorized actor; eventuality dispatch delegates to canonical `assurance::registry::dispatch_decision` rather than maintaining a parallel ID/coverage model; added canonical-registry dispatch regression tests.
- **Repair commit sequence:** `ac35fab7938d3da2880309022d526e1b9038161a`, `4c973651e5c6149e8b3aa6b5f97c7dde1f26f7b1`, `b35d2495f99f756ad56c23e4549506d3012f0954`, `a2ceac9db5c1c79aa51c2b3625ce4f2743b118e2`.
- **Latest-head verification:** PENDING; no check from the latest source head is to be inferred from the earlier run.
- **Independent reproduction:** NOT PERFORMED.
- **Coverage:** no event registry coverage numerator has been promoted. The integration preflight delegates to the existing registry and does not itself implement E001–E160.
- **TGA-Ω remaining gaps:** authoritative adapters to ResearchEventStore, CampaignEvidenceRegistry and TECT-X; persistent event-record emission from each integration path; cross-component fault injection; exact-head checks and independent reproduction.
- **Curriculum:** M14.15 added to `docs/CUMULATIVE_ENGINEERING_CURRICULUM.md`, status UNDER REVIEW.
- **Disposition:** keep PR open. No merge or completion claim until exact-head checks and independent reproduction are available.


### PR #1094 follow-up — duplicate definition compile failure

- At head `f7e591040f79ba6800089a482fba0328a6905dd6`, exact-head Rust assurance failed with E0428 duplicate `compose_assurance`, `UnifiedAssuranceReport`, and `tests` definitions, plus E0425/E0433 stale `EventualityDispatch` references. The C++ differential job's Rust reference failed for the same compile cause; its C++ self-test itself passed.
- Repair commit `4fb2e96886d280016b495c38767eeaa52276e764` removes the duplicated trailing block and retains the first canonical-registry implementation.
- Curriculum module M14.16 records this regression. The final head still requires fresh exact-head CI and independent reproduction; prior successful checks do not carry forward.


### PR #1094 workflow-level zero-job observations

- On exact head `0317174128ecfdcf2fe784202df9581e7f7fe235`, push-triggered runs `52603609637` (`ci.yml`) and `52603611291` (`curriculum-evidence.yml`) concluded failure, but both job-list endpoints returned zero jobs.
- Classification: UNCLASSIFIED / BLOCKED at workflow dispatch/job creation. No source-step failure can be inferred and no pass can be claimed. PR-triggered checks are separately queued on the same head and must be inspected independently.


### PR #1094 — M14.17 UEE coverage interchange conformance

- **Implementation branch:** `feat/unified-assurance-integration`; commits: `6c17f57bc9ff0e60dbe09f7c7606f63ee561c2d8` (pinned schema), `6d277ff252f0a75033ef34ba70d424708928c0f2` (schema adversarial tests), `34fde49da170c303f63796e600ebdf4a03cc32fa` (CI wiring), `b9e34310ea1af33ef821ef1aaeafb62dde53921b` (mapping docs), `0434ea5da39655a15cf6c3038e8049f9b79dd4ec` (integration docs).
- **Contract source:** UEE PR #2 head `b6b1f361449f854310724c3ac60a503698fe617a`; still open at inspection. The schema is pinned provisionally.
- **Direction:** IMIA exports authoritative coverage to UEE. This is not a UEE-to-IMIA importer and does not alter IMIA's canonical registry.
- **Validation:** Rust exporter tests preserve status/applicability and require exact fixture equality; Python Draft 2020-12 tests validate the fixture and reject six malformed/adversarial payload variants. The new Python check is wired into the assurance-orchestrator workflow.
- **Remaining limitations:** no digest-backed evidence bytes in v1; source commit SHA shape is not commit authentication; referenced test execution is not independently verified by schema validation; no TECT-X authorization or 960-obligation completeness claim.
- **Current status:** implementation committed; latest exact-head CI pending; independent clean-checkout reproduction NOT PERFORMED. Curriculum M14.17 added, UNDER REVIEW.


### PR #1094 — latest-head workflow dispatch observations

- **Exact head:** `54bf16d977f9b79cd079157cbd6929ae3b9e34df`.
- Push-triggered runs `52604708843` (`ci.yml`) and `52604711206` (`curriculum-evidence.yml`) concluded failure; both workflow-job endpoints returned zero jobs. Classified UNCLASSIFIED / BLOCKED at dispatch or job creation. No step-level failure is inferable and no pass is claimed.
- Pull-request run `52604713387` (IMIA Omega Assurance Orchestrator) is queued with job `rust-assurance-core`; the broader PR check set is also queued. The newly added schema conformance step has not yet been observed executing.
- **Disposition:** await PR-triggered jobs, inspect actual logs, and rerun/diagnose the zero-job dispatch issue separately. No independent reproduction performed.

## PR #1096 — R25-17 typed DRAT source-line and operation preservation

- **Branch/head at inspection:** `research/r25-wire-record-provenance-kind` / `9731c704004b16644ead1e109d3daa080b07a97b`.
- **Implementation:** explicit Add/Delete kind decoder; record-local source-line and kind preservation theorems; collection-level position-by-position projections for successfully decoded full lists; mixed Add/Delete fixture with nonconsecutive source lines.
- **Exact-head checks:** 13 of 14 named checks passed at inspection; `assurance-integration` remained queued. The aggregate Lean build and axiom/dependency audit were included in the passing canonical-coefficients workflow. No failure was observed in the Lean theorem checks.
- **Residual scope:** Lean proves properties of already-decoded typed records only. Rust byte parser, JSON tokenization/serde correspondence, CNF database transition correspondence, and end-to-end checker soundness remain open.
- **Independent reproduction:** NOT PERFORMED.
- **Curriculum:** R25-17 added above; status UNDER REVIEW.
- **Disposition:** keep PR draft until the last exact-head check completes and independent clean-checkout reproduction is recorded.


## 10. R25 DRAT wire literal projection repair — PR #1103

**Work item:** [PR #1103](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1103)  
**Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`  
**Initial failing head:** `3b62c1f37068dc053a36d45f48ce533d65186b30`  
**Repair commit:** `35262d6cb12d3ee679c13b791538b4c692145d97`

### Observed failure and root cause

The exact-head `IMIA three-language assurance` Lean job built the bridge module, then failed compiling `DRATWireRecordBridgeFixtures.lean` at lines 141 and 150. The diagnostic contexts showed that `hpositive` and `hvar` already had exactly the target propositions, while `norm_num at ...` left those goals open. The aggregate `lake build IMIA` failed on the same fixture target. This is a fixture proof-script defect, not a failure of the two projection theorem declarations.

### Correction

Replace the two ineffective normalization tactics with `exact hpositive` and `exact hvar`. The theorem statements and decoder definition are unchanged. Existing Rust and Python assurance jobs passed; the Lean axiom audit and adversarial fixture steps were skipped because the Lean build failed.

### Eventuality dispositions for this PR scope

| Event | Detection | Classification | Handling | Evidence | Recovery | Governance |
|---|---|---|---|---|---|---|
| Projection fixture leaves goal open | PASS (Lean diagnostics) | PASS (fixture proof failure) | PASS (exact hypothesis application) | PASS (artifact + exact commit) | NOT_TESTED | NOT_TESTED |
| Projection theorem itself fails to compile | PASS (Lean target) | NOT_APPLICABLE to observed failure | PASS (module built) | PASS (build log) | NOT_TESTED | NOT_TESTED |
| Axiom audit after failed build | PASS (workflow skipped) | PASS (skipped, not pass) | BLOCKED | NOT_TESTED | NOT_TESTED | BLOCKED |
| Cross-language wire refinement | NOT_TESTED | NOT_TESTED | NOT_IMPLEMENTED in this PR | NOT_TESTED | NOT_TESTED | NOT_TESTED |
| Independent clean-checkout reproduction | NOT_TESTED | NOT_TESTED | NOT_TESTED | NOT_TESTED | NOT_TESTED | NOT_TESTED |

These are scoped event dispositions, not a percentage coverage claim. The repository's canonical E001–E160 catalog, universal registry, ResearchEventStore and TECT-X governance remain authoritative; this PR does not create a parallel event catalog or reproduction authority.

### Residual gaps and next gates

- Re-run Lean build, theorem axiom audit and adversarial fixtures at the repaired exact head.
- Re-run aggregate `lake build IMIA`; the earlier aggregate failure was the same fixture target.
- Inspect CI and curriculum-evidence workflows and their exact-head logs.
- Independently reproduce from a clean checkout.
- Keep the PR draft until all required gates pass.

**Curriculum disposition:** repair implementation committed; verification pending. This cycle does not establish Rust-to-Lean parser refinement, DRAT checker soundness, or any P-vs-NP theorem.

## Follow-up to PR #1092 — snapshot/projection consistency hardening

- PR #1092 merged at `1f811b14753bab06c8a484607906208673ff1306` before this additional integrity repair was pushed. The repair is therefore isolated in a new branch/PR rather than being described as part of the already-merged PR.
- New branch: `fix/tga-m2-snapshot-projection-integrity`.
- The round-trip adapter now rebuilds the canonical envelope from the reconstructed `ScientificSystem` at the original revision and rejects any mismatch against the supplied envelope.
- Regression tests cover tampering with the visible node projection and tampering with the retained source snapshot while preserving the system ID.
- Curriculum module M2.5 records the defect, repair, evidence boundary and pending gates.
- Exact-head CI and independent reproduction remain pending.


## PR #1098 follow-up — snapshot-only tampering counterexample

- **Observed failing exact-head run:** M51 equivalence checks run `52603425574`, job `162774920814`, at source head `acac409533bb48a6bf590f0edbd626b029dba654`. The full Python suite reported 1 failed, 2571 passed, 40 skipped, and 35 subtests passed. Targeted `tests/test_equivalence_m51.py` passed. The failure was `test_round_trip_rejects_tampered_snapshot_even_when_state_id_matches`: no error was raised after changing the snapshot title.
- **Root cause:** the title is stored only in the retained snapshot. Regenerating the visible structured projection from that changed snapshot cannot detect an isolated change to a field with no second representation.
- **Repair:** commit `85e6f538feea6bcac09b08a5de8ee5fbe9fe6480` adds a separate SHA-256 digest record over the canonical snapshot bytes and checks it before parsing; commit `f5cdd7e948d49db680dae1ba441affd9e3cd8b92` adds missing/tampered digest tests and updates snapshot-only tamper expectation; commit `a293fabf91250d97a60209ec1e2a6c802f667d3d` records M2.6.
- **Test coverage:** visible projection tamper, snapshot-only tamper, missing digest, and digest tamper.
- **Security boundary:** the digest is stored inside the same mutable envelope. It detects isolated modification, not a malicious actor who can replace both snapshot and digest. Trusted external digest/signature and protected storage remain necessary for authenticity.
- **Current verification:** exact-head CI after the digest repair is pending. The failed counterexample is retained and not erased. Independent reproduction NOT PERFORMED.


### PR #1098 workflow-level zero-job observations

- On exact head `667b7505c6edc6069c4566d6c2254feb8aff3596`, push-triggered runs `52603813839` (`ci.yml`) and `52603811502` (`curriculum-evidence.yml`) concluded failure, but both job-list endpoints returned zero jobs.
- Classification: UNCLASSIFIED / BLOCKED at workflow dispatch/job creation. No source-step failure can be inferred. PR-triggered checks are separately queued on the same head and must be inspected.


### PR #1098 — TGA lint gate counterexample and repair

- **Observed:** PR workflow run `52603944284`, job `162776738361`, checked out merge commit `92873e9874fd320ccb4bf09760ea2ee845c70c7c` containing PR head `2b37bbe492d00b9aa14700c6fae6bdac52654457`.
- **Failure:** Ruff `I001` reported a missing blank line between `json` and `pytest` imports in `tests/test_tga_typed_tic_adapter.py`. Schema validation and TGA regression tests were skipped. This is a lint failure, not a test assertion failure.
- **Repair:** commit `9a0fe5cd4cc92995e0d05ee0e532eba1e847da8f` inserts the required import-group separator; no executable adapter logic changed.
- **Current head after curriculum and continuity updates:** pending final exact-head fetch. All prior CI evidence is stale for the new head.
- **Security boundary unchanged:** embedded SHA-256 is an integrity check against isolated changes, not authentication when the snapshot and digest can both be rewritten.
- **Verification:** repaired-head exact PR checks, full-suite rerun, and independent reproduction are pending. Do not promote M2.6 beyond UNDER REVIEW.

### PR #1098 — merge reconciliation with `main`

- Merged `origin/main` at `901c80d42f1aaf1c68bc3e4fe2b576da79368847`. PR #1097 had already landed equivalent digest and projection checks, so `main`'s adapter is retained unchanged and this branch's prefixed digest format is superseded.
- Remaining contribution: one wrong-digest-value regression test plus the M2.5/M2.6 history.
- Exact-head CI and independent reproduction remain pending.


## R25-19 — successful DRAT wire literal excludes the terminator

**Work item:** implementation branch `research/r25-wire-literal-nonzero-domain`; PR creation follows the source commit.  
**Base:** merge commit `1402161525bb61052a906170ba6d7846e9f03460`.  
**Scope:** Lean typed-value adapter only; no Rust byte-parser refinement is claimed.

### TGA-Ω finding

The decoder already rejected zero and PR #1103 proved variable-index and polarity projections under a successful-decode hypothesis. A reusable theorem exposing the nonzero precondition was absent. This matters because zero is the clause terminator in the wire format and must never be treated as a semantic literal.

### Implementation

Added `decodeWireLiteral_success_nonzero`: if `decodeWireLiteral wireLiteral = some decoded`, then `wireLiteral ≠ 0`. The proof derives contradiction from the existing `decodeWireLiteral_rejects_zero` theorem; it does not alter decoder behavior or weaken any domain check. Added positive, negative, and universally quantified regression fixtures.

### Event dispositions

| Local occurrence | Detection | Classification | Handling | Evidence | Recovery | Governance |
|---|---|---|---|---|---|---|
| Successful decode of zero | PASS by existing zero-rejection theorem | PASS | PASS: decoder returns none | Lean theorem source | NOT_APPLICABLE | Pending exact-head build |
| Downstream theorem assumes successful decode but omits nonzero fact | Gap identified by source inspection | FORMAL_CONTRACT_GAP | New reusable implication theorem | New fixture obligations | NOT_TESTED | No claim promotion before kernel build |
| Fixture proof or import fails | Lean build gate | BUILD_FAILURE | Preserve diagnostics and block theorem acceptance | Exact commit-bound workflow | Repair with minimal proof change | Pending |

### Verification and limits

Implementation is committed only after the GitHub source update succeeds. Lean kernel compilation, axiom/dependency audit, aggregate build, and clean-checkout reproduction remain pending until observed at the exact PR head. This theorem is a local decoder-domain fact; it does not establish JSON parsing correctness, Rust/Lean refinement, DRAT checker soundness, or P vs NP.

**Curriculum disposition:** IN_PROGRESS; no module completion or coverage percentage is asserted.


### PR #1103 post-repair verification correction

The earlier "verification pending" disposition above is superseded by the later exact-head evidence: at repaired head `634ddb6404bff0219174695848947b9812076338`, run `52614426901` completed successfully across Rust contract, Python adapter, and Lean formal jobs. The Lean job completed the formal library build, RAT axiom audit, adversarial fixtures, and DRAT sequence axiom audit. Eventuality catalog validation `52614426908`, universal registry `52614426913`, and canonical polynomial coefficients `52614426839` also passed. The general push `ci.yml` and `curriculum-evidence.yml` runs failed with empty job-list responses, so their causes remain BLOCKED / unclassified; no step-level failure can be inferred. Independent clean-checkout reproduction and Rust-to-Lean refinement remain NOT PERFORMED / NOT IMPLEMENTED in PR #1103.



## R25-20 — DIMACS variable-count refinement of DRAT literal decoding

**Base:** R25-19 merge commit 063634f44456e34d7c70a7ffd502d0ca02acd32d.  
**Branch:** research/r25-wire-variable-bound-refinement.  
**Scope:** variable-domain semantics at the typed literal boundary; not full JSON-byte parsing or a Rust-to-Lean executable refinement theorem.

### TGA-Ω finding

The Rust parser decode_drat_records(proof, vars) rejects literals when unsigned_abs() > vars. The existing Lean decodeWireLiteral checked the signed-i64 range and zero terminator but had no DIMACS-header variable-count parameter. Consequently, the Lean typed adapter could accept a literal such as 3 even when the source DIMACS header declared only two variables. This is a concrete semantic gap, not merely missing documentation.

### Implementation

- Added decodeWireLiteralWithin variableCount, retaining the existing signed-i64 and zero checks while enforcing the header's declared variable bound.
- Added decodeWireLiteralWithin_success_in_range, proving successful bounded decoding yields a variable identifier below the declared count.
- Added decodeWireClauseWithin; its mapM behavior rejects the entire clause if any literal is out of range.
- Extended Rust wire-contract tests for inclusive positive/negative boundary acceptance, zero-variable rejection, and rejection of a later invalid record without returning a partial sequence.

### Event dispositions

| Event | Detection | Classification | Handling | Evidence | Recovery / governance |
|---|---|---|---|---|---|
| Literal exactly at declared upper bound | Boundary fixtures and Rust parser tests | VALID_BOUNDARY | Accept | Lean/Rust exact fixtures | Pending exact-head builds |
| First positive/negative literal above bound | Negative fixtures and Rust tests | OUT_OF_RANGE | Reject whole clause/record sequence | Lean decision fixtures and Rust error assertion | Preserve failure; no partial output |
| Nonzero literal with variableCount = 0 | Zero-domain fixture and Rust tests | EMPTY_DOMAIN | Reject | Lean and Rust fixtures | Pending exact-head builds |
| Any successful bounded decode violates index bound | General Lean theorem | INVARIANT_VIOLATION if observed | Theorem obligation fails closed | Kernel build and axiom audit required | Block claim pending formal verification |
| Rust and Lean disagree at range boundary | Differential fixture comparison | CROSS_LANGUAGE_DISAGREEMENT | Quarantine both results and minimize case | Exact shared test vectors | Repair only after cause established |

### Limits

This narrows the semantic gap at literal bounds. It does not parse Rust JSON in Lean, prove Serde enum/tag correspondence, prove source-byte tokenization refinement, or establish DRAT proof soundness. Independent clean-checkout reproduction remains pending. Curriculum disposition: IN_PROGRESS.


### R25-20 first exact-head CI failure and correction

At source head 95417b769616c4bfb0ad0babe06701c59c604f5d, Rust CNF companion run 52617676536 failed at the formatting gate only. Its job log showed rustfmt wanted a single blank line before the first newly added test. This is a formatting-only failure; the new Rust tests had not yet executed in that job. The correction removes the extra blank line in commit cd7a52ea50d61e9b29c513ff8813da250462d28a. All results from the earlier head are stale for acceptance of the corrected head. The concurrent three-language Rust contract job passed, but it targets rust/independent_review and does not substitute for rust/imia-cnf tests.

## 2026-12-29 — UEE–IMIA interoperability novelty findings (M14.18)

- IMIA PR #1102 merged at `901c80d42f1aaf1c68bc3e4fe2b576da79368847`; its typed crosswalk has five operational mappings, UEE Verification gate-only, and IMIA Recovery host-specific.
- Companion UEE PR #5 inspected at `ac4e72d234693cacd9c827bf97c459ee7059c6bc`, open/draft; exact-head CI #52614066125 passed format/tests/Clippy. It validates exact snapshot bytes, SHA-256 digests, E001–E160 continuity, duplicated definitions, dependency reciprocity, and exclusions.
- Novelty: semantic non-isomorphism is encoded in directional types rather than positional mapping; local assessment, event history, evidence/reproduction, and claim authorization remain separate authorities.
- SHA-256 integrity is not authenticity. Successful import is not coverage PASS or TECT-X acceptance.
- 160×6=960 is possible assessment cardinality, not verified coverage. Six lifecycle dimensions differ from TGA-Ω's ten topology dimensions. Unknown mappings remain UNCLASSIFIED.
- Documentation-only increment: no runtime adapter or coverage/evidence/governance state changed. IMIA-side importer NOT IMPLEMENTED; independent reproduction NOT PERFORMED.
- Curriculum module M14.18 is UNDER REVIEW. Next work: after UEE importer release, add a read-only IMIA adapter using existing registry, ResearchEventStore, CampaignEvidenceRegistry, and TECT-X, with stale-source, drift, replay, and authorization fault tests.


### R25-20 second exact-head failure: Lean proof tactic correction

At PR head `9bf350478722a1a7ee919fedfecae6c0ec0b6c55`, the Rust CNF companion (run `52618978060`) and DRAT assurance (run `52618977978`) passed formatting, Rust library and typed-wire tests, Clippy, schema validation, and pinned DRAT-trim differential fixtures. The eventuality catalog validator (`52618977956`) and universal registry (`52618978013`) passed. The fresh-hosted-runner E19 DRAT reproduction (`52618977993`) passed its E17/E18 corpus, but it is not independent reproduction of the new Lean bound theorem.

The three-language assurance run (`52618977951`) and canonical-polynomial workflow (`52618978243`) both failed during the aggregate Lean build at `DRATWireRecordBridge.lean:346`: `Tactic split failed: Could not split an if or match expression in the type`. The failing tactic was the proof's attempt to split after simplification had already reduced the conditional. This is a Lean proof-script defect, not evidence that the bounded decoder counterexample is accepted. Replaced the brittle `split` sequence with an explicit `by_cases` on `raw.varId < variableCount`, preserving the theorem statement and fail-closed negative branch. Correction committed as `e1e0b56d43cc6151f363e5d330ffd110f6217448`; all results at `9bf3504...` are historical for acceptance and must be rerun at the corrected head.

The generic push `ci.yml` and `curriculum-evidence.yml` runs (`52618969727`, `52618971644`) returned failed conclusions with empty job lists. Their causes are unclassified/BLOCKED; no specific step failure is inferred. Lean axiom audits and adversarial Lean fixtures were skipped because the preceding Lean build failed. The correction is pending exact-head Lean build, axiom audit, and downstream checks.

## R25-20 — UEE–IMIA fail-closed runtime event bridge

**Work item:** IMIA PR #1108, branch `feat/uee-imia-runtime-bridge-v1`.

### Discovery

IMIA has three distinct runtime authorities: a durable SQLite ResearchEventStore, an in-memory CampaignEvidenceRegistry, and an in-memory TECT-X Controller. Treating their state as one transaction would overstate durability and atomicity.

### Implementation

The new adapter validates exact caller-supplied catalog and registry bytes against SHA-256 pins, requires the canonical schemas/authority declaration and complete ordered E001–E160 inventory, checks duplicated definition fields, validates a campaign run and its output/reproduction/evidence, observes an explicit accepting TECT-X decision covering the campaign evidence, and appends a hash-chained observation to ResearchEventStore.

### Limits

SHA-256 proves byte equality against the supplied expected digest, not source authenticity. The adapter does not persist the in-memory authorities, perform a TECT-X transition, promote coverage, or prove that a catalog handler executed. It is not a cross-store transaction.

### Verification status

Focused tests were added. Exact-head workflow evidence and independent clean-checkout reproduction are pending; this record must not be treated as verified until those gates complete.



### R25-20 — post-merge exact-head verification

**Merged PR:** #1107. **Merge commit / exact tested source head:** `350caf7fb9e0c0082c1ca1d68d3620deacac493f`. **Merge commit:** `cb13cfc8073e5d47bcf7d22195ef122231d080e6`. PR closed and merged 2026-12-29.

At exact tested head `350caf7...`, the previously failing Lean proof correction is now verified by the successful IMIA three-language assurance workflow `52621090212`: Python adapter, Rust contract, and Lean formal jobs all passed. The Lean job completed the pinned toolchain check, formal library build, RAT preservation axiom audit, RAT semantic adversarial fixtures, DRAT sequence theorem axiom audit, and retained diagnostics. The canonical-polynomial workflow `52621090072` and polynomial representation equivalence `52621090182` also passed.

Other exact-head successful workflows:
- Rust CNF companion `52621090062`: format, tests, Clippy.
- DRAT assurance `52621090148`: schema, format, Rust tests, typed-record fixture integration, Clippy, pinned DRAT-trim build and differential unit-deletion/absent-deletion checks, evidence manifest.
- C++ CNF witness verifier `52621090111`: compiler and positive/adversarial fixtures.
- C++17 independent text-DRAT checker `52621090250`: strict build, unit/adversarial fixtures, Rust differential, pinned DRAT-trim differential, conformance corpus, sanitizers.
- Eventuality catalog validation `52621090282`: JSON documents, event schema, 160-event catalog, whitespace.
- Universal Eventuality Registry `52621090213`: Rust assurance and registry contract; canonical catalog/registry validation and ResearchEventStore ingest bridge.
- E19 independent DRAT reproduction `52621090161`: fresh hosted runner checked out exact target commit, independently built Rust/C++ checkers and pinned DRAT-trim, reproduced E17/E18 corpora, validated evidence manifest.
- Additional successful exact-head checks: M51 ResearchOS assurance `52621090193`, M51 equivalence `52621090228`, SageMath reference `52621090209`, Rust/C++ SAT witness differential `52621090210`, Lean identity obligation `52621090170`, E14 axiom fixture `52621090153`, real Lean replay `52621090290`, E14 dependency exporter `52621090277`, Lean-to-Rust CNF bridge `52621090259`, polynomial representation `52621090182`, canonical polynomial coefficients `52621090072`.

**Unresolved workflow-level failures:** generic push CI `52621085214` and curriculum-evidence intake `52621086869` concluded failure but their GitHub job APIs returned `total_count=0`, with no step logs or job IDs. Their cause is UNKNOWN / UNCLASSIFIED, not attributed to source code. These failures are not reclassified as passes. The workflow definitions are present on main; further investigation requires GitHub Actions run/check-suite diagnostics or an actionable rerun with jobs.

**Evidence boundary:** successful aggregate Lean build and axiom audits verify the formal library and audited declarations at this commit; they do not establish DRAT checker soundness in general. E19 reproduces its E17/E18 corpus, not an independent reproduction specifically of the new DIMACS-bounded Lean theorem. Rust/Lean boundary fixtures compile as part of the Lean formal build, but a dedicated Rust-vs-Lean differential runner for the new bound boundary is still not separately recorded. Full JSON-byte-to-Lean refinement remains NOT IMPLEMENTED. No unrestricted complexity conclusion or P ≠ NP claim follows.

**Disposition:** R25-20 implementation and its scoped formal obligations are verified at the merged commit; independent reproduction of the specific new cross-language bound contract remains NOT PERFORMED. Broader workflow-level push failures remain BLOCKED / UNKNOWN.


## 2026-12-29 — IMIA-ALR strict lint repair and shared-journal bridge (PR #1116)

**Branch:** `feat/imia-alr-rust-evidence-verifier-v2`. **Starting head:** `add87d7b2770b65e7d9bd62a8473322d8446433f`. **Latest authored head at this entry:** `8a3090c97e35247c13cba45df180f5f8b320855f` (recheck before relying on it; later commits invalidate earlier workflow evidence).

### Observed failure and root cause

The prior exact-head Actions run passed the ALR regression suite, Rust formatting, and the Rust verifier tests (57 passed, 0 failed), but Clippy failed in `rust/independent_review/src/alr_evidence.rs` on `unnecessary_map_or` and `collapsible_if`. The focused workflow skipped catalog/interoperability steps because the lint step failed first. The three-language Rust contract job had the same two Clippy diagnostics. The catalog validation workflow and multiple independent workflows passed; they did not override the Clippy failures.

### Repair and architecture decision

Replaced the flagged Option predicate with `is_none_or` and collapsed the nested eligibility condition without changing verifier policy. Then inspected the existing Rust assurance EventJournal, canonical event model, ResearchEventStore, CampaignEvidenceRegistry, and TECT-X boundaries. Rather than create a parallel ALR event store, added `assurance::alr_eventuality` as a typed adapter to the existing EventJournal. ALR-EVT-### remains local and is persisted as `UNCLASSIFIED` until a reviewed E001–E160 mapping exists. The local identifier is retained in event_type/evidence_refs; existing EventRecord validation blocks unclassified promotion.

### Changed components

- `rust/independent_review/src/alr_evidence.rs`: strict Clippy repair.
- `assurance/src/alr_eventuality.rs`: local ALR occurrence adapter and focused tests.
- `assurance/src/lib.rs`: export adapter.
- `docs/ALR_EVENTUALITY_MASTER_MATRIX.md` and `docs/ALR_UEE_ASSURANCE_CROSSWALK.md`: persistence and authority boundary.
- This continuity entry.

### Verification and limits

At the previous head, 57 Rust tests passed and formatting passed, but Clippy failed; those results are historical and do not verify the repair. New adapter tests cover local-ID retention, rejection of unclassified promotion, and append/read through the shared journal. Exact-head CI for the repair and adapter is pending; no test pass is claimed for the new code. Runtime invocation from the ALR verifier CLI, crash/restart and stale-lock recovery drills, independent reproduction, and formal correspondence are NOT RUN. The existing EventJournal is append-only at its API boundary, not a cryptographic hash chain. ResearchEventStore, CampaignEvidenceRegistry, and TECT-X remain distinct authorities.

**Disposition:** IN PROGRESS / exact-head CI pending. Do not mark ALR event handling verified or merge PR #1116.


### PR #1116 follow-up — cross-language digest mismatch and next verification gate

At commit `955499244e1235bba759b3b8d38e04aeb67363e9`, the ALR workflow passed Python regression, Rust formatting, the independent Rust verifier tests/build, Clippy, and the catalog validator. The Python-to-Rust interoperability test failed with `bundle content digest mismatch`. The exact log shows the verifier rejected the bundle at the top-level digest check; it does not show a Rust/Python payload byte comparison.

A plausible source is the volatile `reading_age_seconds` diagnostic, which is computed from adjacent wall-clock timestamps and can produce sub-millisecond floats whose Python/Rust JSON spellings differ. The value is not used for the stop decision; freshness logic uses the unrounded age. The report field is now rounded to milliseconds, and a deterministic unit test was added. This is a testable repair hypothesis, not a confirmed root cause until the exact-head interoperability test passes.

The shared-journal adapter test was added to the ALR workflow, and the workflow was added to the central `workflow_run.workflows` inventory. The latest source head at the time of this follow-up is `50bd47306ae19f4f1b5023e191231cc7025c1f3b`; subsequent documentation/CI commits require another exact-head check. The later workflow runs returned failure with zero jobs and no downloadable logs, so their causes remain UNKNOWN / UNCLASSIFIED. No new exact-head pass is claimed.

## R25-21 — DIMACS-bounded typed DRAT record contract

- **Base:** `main` at `01ed13158c1c32be2904d52833a1986b5f600e83`; follow-up branch `research/r25-record-level-variable-bound-contract`.
- **Pre-change finding:** R25-20 introduced `decodeWireLiteralWithin` and `decodeWireClauseWithin`, but the existing `decodeWireRecord` / `decodeWireRecords` entry points remained unbounded. A downstream consumer could therefore select the legacy collection adapter and bypass the newly introduced DIMACS variable-count constraint.
- **Implementation:** added `decodeWireRecordWithin(variableCount, record)` and `decodeWireRecordsWithin(variableCount, records)`. Both preserve operation kind, literal order, and source-line provenance while rejecting zero-line records and any literal outside the declared variable domain. Collection decoding is all-or-nothing.
- **Formal obligations:** added a record-level clause projection theorem and a collection-level theorem showing successful bounded sequence decoding equals the ordered `mapM` of bounded input clauses. Added Lean fixtures for inclusive positive/negative bounds, an out-of-range literal after an in-range literal, later-record rejection, zero-variable empty-clause acceptance, and zero-variable literal rejection.
- **Rust regression coverage:** tests cover Add and Delete records, positive/negative inclusive bounds, later invalid Add/Delete records, whole-sequence rejection, zero-variable empty clauses versus nonzero literals, and physical source-line preservation.
- **Architecture boundary:** the unbounded legacy decoder remains available for compatibility; callers requiring DIMACS validity must use the explicit `Within` APIs. This increment does not silently change old call sites. A follow-up audit should identify and migrate any security-sensitive consumer still calling the unbounded adapter.
- **Verification status:** implementation committed on branch; exact-head Rust/Lean workflows and independent cross-language reproduction are PENDING. No test or theorem is marked passed until the hosted run is inspected.
- **Limitations:** no JSON-byte parser refinement, Serde/Lean byte-level equivalence, DRAT soundness proof, or P-vs-NP conclusion is claimed.
- **Disposition:** IN PROGRESS; keep PR draft until exact-head builds, tests, axiom audits, and relevant adversarial checks pass.


### R25-21 exact-head failure and correction — Rust formatting

- **Observed head:** `f54698ef8c1f5e492008fe201fc28affc6a3c0d1`; PR merge-checkout `a2eb89d3c5f2dddf207d0a1de1eea6b555748ae2`.
- **Failure:** Rust CNF workflow `52624682065`, job `162847676664`, failed at `cargo fmt --manifest-path rust/imia-cnf/Cargo.toml -- --check`; tests and Clippy were skipped.
- **Root cause:** formatting-only differences in the newly appended integration tests (extra blank line and line wrapping). No compiler or semantic test failure was observed because those steps did not run.
- **Correction:** adjusted whitespace and rustfmt line wrapping in `rust/imia-cnf/tests/drat_record_wire_contract.rs`; repair commit `d2b424adf0b08b284cc0c936dec3c16afe42ef84`.
- **Status:** original failure retained. Corrected-head formatting, Rust tests, Clippy, and Lean build remain pending until rerun logs are inspected.


### R25-21 Rust exact-head verification

- Workflow `52624844372` tested PR head `ab707253624616f41c425a94588cfc0a37af64ff` and completed **PASS**. Rust CNF formatting, all-target tests, and Clippy with warnings denied all passed.
- This run includes the R25-21 Rust record-boundary regressions and the corrected formatting from `d2b424adf0b08b284cc0c936dec3c16afe42ef84`.
- The initial formatting failure remains recorded above. This passing rerun supersedes it for the Rust CNF gate only.
- Lean aggregate build and formal axioms/adversarial checks are still in progress at the time of this entry; independent reproduction of the new record-level contract remains NOT PERFORMED.



## R25-22 — bounded-only Lean record API and consumer migration

- **Branch / parent work:** `research/r25-record-level-variable-bound-contract`, extending draft PR #1110 after R25-21.
- **Audit method:** repository-wide GitHub code search for `decodeWireRecord`, `decodeWireRecords`, and the associated projection theorems, followed by inspection of the live bridge and fixture sources.
- **Finding:** the unbounded Lean record and collection adapters had no production/module consumers outside `DRATWireRecordBridgeFixtures.lean`; the only active call sites were the bridge's own fixtures. Rust's `decode_drat_records(proof, vars)` already requires the DIMACS variable count and rejects out-of-range literals.
- **Change:** removed the unbounded `decodeWireRecord(record)` and `decodeWireRecords(records)` entry points. Migrated the legacy fixture cases to `decodeWireRecordsWithin 3`; R25-21 bounded entry points are now the only record/collection adapters in the bridge.
- **Formal preservation:** added bounded record theorems for source-line and operation-kind preservation; added bounded collection theorems for cardinality, ordered source lines, and ordered operation kinds. The existing bounded ordered-clause theorem remains.
- **API consequence:** this is a deliberate compile-time breaking change for any out-of-repository Lean consumer that used the unbounded names. Such callers must provide the formula's declared variable count. No external consumer migration is claimed because none is represented in this repository's code search.
- **Verification:** new exact-head Lean aggregate build and axiom audits are pending; no proof is marked passed from source inspection alone. Rust parser remains unchanged in this increment. Independent cross-language reproduction and JSON-byte-to-Lean parsing remain open.
- **Disposition:** IMPLEMENTED / VERIFICATION PENDING. Draft PR remains unready to merge until exact-head Lean and relevant assurance workflows pass.



### R25-22 exact-head workflow intake

- **Code head:** `2bde72b26f45c633ef5375e1253f0ec33854fa77` contains the bounded-only Lean API migration and fixture changes. Documentation-only commits subsequently advanced the branch to `fc9e25d51542180e4f405cf7d98399b4e23707d6`; no Lean/Rust source changed after the code head.
- **Queued PR checks:** IMIA three-language assurance `52625810020`; Rust CNF `52625810286`; real Lean replay `52625810440`; C++17 DRAT `52625810142`; Universal Eventuality Registry `52625810122`; E14 axiom fixture `52625810035`; eventuality catalog `52625810005`; Lean-to-Rust CNF bridge `52625810162`. These runs were still queued at last inspection; no pass is claimed.
- **Independent reproduction:** E19 workflow `52625809952` completed successfully, but its recorded scope is the E17/E18 corpora. It is not independent reproduction of the R25-21/22 bounded Lean record API.
- **Generic push failures:** `ci.yml` run `52625802284` and `curriculum-evidence.yml` run `52625803723` failed with no jobs exposed by the GitHub job API. Cause remains UNKNOWN / UNCLASSIFIED.
- **Disposition:** R25-22 source changes are committed; formal and dependent verification is PENDING. Keep PR #1110 draft.

### R25-22 exact-head Lean failure and repair — verification pending

- **Observed source head:** workflow 52625810020 (IMIA three-language assurance), Lean job 162851498337; aggregate Lean build failed in IMIA.Complexity.DRATWireRecordBridgeFixtures.
- **Root causes:** (1) the fixture module still referenced decodeWireLiteral_positive, decodeWireLiteral_varId, and decodeWireLiteral_success_nonzero, but the bridge module no longer declared those projection theorems; (2) the finite cardinality fixture used a simplifier proof that did not close its concrete Option.map goal.
- **Repair commits:** acab0a93c46466c92b265899c49826a992ac4fa4 restores the three projection theorems with explicit successful-decode hypotheses; 7b0a0df47c1e25a759a676a46b9fd8be58f08748 changes the finite cardinality fixture to kernel-reducible decide.
- **Preserved scope:** theorem projections describe the existing signed-i64 typed decoder only. They do not prove JSON-byte parsing, Rust Serde refinement, DIMACS-bounded semantic correctness beyond the existing bounded theorem, or DRAT soundness.
- **Verification:** corrected-head three-language Lean, aggregate build, axiom audits, and dependent workflows are queued as of this entry. Earlier R25-22 passes for Rust CNF, real Lean replay, registry validation, and catalog validation were at the prior head and are not promoted as exact-head verification of these two repairs.
- **Independent reproduction:** NOT PERFORMED for R25-22.
- **Disposition:** IMPLEMENTED; verification pending. Keep PR #1110 draft until the corrected head passes all required checks.

- **Proof-script hardening:** commit 3961b54bcb3e1a81fb60879a67dc45e476ba5b15 rewrites the nonzero theorem as an explicit contradiction introduction and substitution, avoiding reliance on tactic-generated negation shape. This is a proof-script robustness adjustment; it does not change the theorem statement or decoder behavior.
- **E19 scope check:** fresh-hosted-runner E19 run 52628143787 completed successfully, reproducing its E17/E18 DRAT reference/profile corpus and E22/E23/E24 fuzz, metamorphic, and adversarial suites. It uses reference commit 2e3b2dc0ecf938addbd779d42877b6ed69d9a985. It is not independent reproduction of the R25-22 Lean bounded record API or its newly restored projection lemmas.



## PR #1121 — GTP-01 universal theorem contract Ω∞ repair

- **Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`
- **PR:** [#1121](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1121)
- **Branch:** `feat/general-purpose-theorem-contract-v1`
- **Repair baseline:** `2987dc27f7383c151fec06ab8174afdf0e491058`
- **Latest exact-head inspected at this entry:** `6f294923c98db1b98173403230edbd73e1b6b9a1`
- **Initial failures:** permissive Python contract validation, missing field/schema parity, no exact statement/conclusion binding, no explicit self-dependency guard, and no GTP-local eventuality overlay with executable catalog validation.
- **Correction:** strict contract validation; added boundary tests; 23-event component overlay; strict schema and validator; CI hook; updates to existing eventuality matrix, coverage, state, recovery, failure injection, and acceptance records.
- **Architecture:** canonical E001–E160 remains unchanged. GTP-local event scope IDs remain UNCLASSIFIED pending canonical taxonomy approval. Existing Rust EventJournal and ProofRegistry are reused; no duplicate authority created.
- **Event coverage:** 23 local entries; each of detection, classification, handling, evidence, recovery, and governance is 0/23 PASS, 23/23 NOT_TESTED. Catalog validation does not count as runtime coverage.
- **Exact-head CI:** workflows observed queued at the last poll; no passing result established.
- **Independent reproduction:** NOT PERFORMED.
- **Formal proof/refinement:** NOT IMPLEMENTED for this component overlay.
- **Residual TGA-Ω gaps:** direct GTP-to-Rust event-emission adapter; per-event fault injection/recovery; exact-head CI/log inspection; independent reproduction; canonical event mapping review.
- **Curriculum:** cycle recorded in `docs/CUMULATIVE_ENGINEERING_CURRICULUM.md`; UNDER REVIEW.
- **Disposition:** keep PR #1121 open and draft. Do not merge or promote claims until exact-head acceptance gates and independent reproduction are satisfied.


### PR #1121 GTP-01 repair — latest implementation addendum

- Latest GTP implementation/documentation commit before this continuity update: `e1ef56a60870eeffc6eb36aac47a539fa2e14508`.
- Curriculum addendum commit: `4ba8ac25733f16aeeaf9fbb1efb61c74ac4662fd`.
- Local GTP eventuality inventory: 23 identified entries; all canonical mappings UNCLASSIFIED pending taxonomy authority review.
- Coverage: detection 0/23 PASS; classification 0/23 PASS; handling 0/23 PASS; evidence 0/23 PASS; recovery 0/23 PASS; governance 0/23 PASS. All statuses NOT_TESTED.
- Exact-head CI: two push-triggered workflow runs (CI and curriculum evidence) completed FAILURE with zero jobs returned by the GitHub Jobs API; root cause UNKNOWN. Fifteen PR check runs were queued at the latest check-run inspection. No successful exact-head gate established.
- Direct GTP-to-Rust EventJournal emission, per-event fault injection/recovery tests, independent reproduction, and Lean/Rust refinement remain pending.
- PR remains OPEN and DRAFT. No merge, claim promotion, or completion assertion authorized.


### GTP-01 Rust scoped event append increment

- **Rust code commit:** `1a595eba820a7a7c8bc109a7807614571e049ba4`.
- Added Rust EventJournal scoped append for GTP-local IDs 001–023; canonical event_id is forced to UNCLASSIFIED and local scope is retained in event_type.
- Added two Rust regression tests. Exact-head execution pending.
- Python-to-Rust invocation bridge and complete event-specific state transitions/recovery remain NOT IMPLEMENTED.
- All 23 event coverage dimensions remain NOT_TESTED; no coverage PASS is inferred from these tests before they execute.


### GTP-01 schema/runtime parity addendum

- **Latest implementation commit before curriculum update:** `8e5a874b578ad86cd6c644efca77c3b8839561cd`.
- **Curriculum record commit:** `e44732c0c625e336b7e427952ace9c4838f37827`.
- Corrected JSON Schema proof-obligation contract to accept either non-empty statement or text; Python validator now checks optional artifact fields and assumption dependency references.
- Added schema/runtime parity tests and removed an unused import.
- Exact-head CI remains pending; no test PASS claimed.


### GTP-01 focused validation workflow

- **Workflow code commit:** `01d2764ee979f6da28acaa8d035159c32ea996e6`.
- **Curriculum update commit:** `6330cd009ca96829b909edf25c6a22809eab6d8a`.
- Existing Eventuality catalog validation workflow now triggers for GTP contract/schema/catalog/test paths and runs schema parsing, catalog validator, Ruff, and GTP theorem/event regression tests.
- Exact-head focused run observed queued; no test result yet.
- CI and curriculum-evidence push workflows still fail at workflow level with zero jobs available through the Jobs API; root cause UNKNOWN and logs unavailable.
- No independent reproduction or formal refinement proof. Keep PR open and draft.


### PR #1121 — theorem-contract adversarial boundary follow-up

- **Latest implementation head recorded:** `b56daab1918364e9f27a215a7ec7449497d1a105`.
- Corrected Ruff findings and two Python test-fixture defects in earlier commits; added fail-closed handling for non-string enum values in theorem formalization status, scope kind, variable quantifier, and obligation status.
- Added parameterized malformed-array/object regression cases.
- CI remains unverified at the newest head. The observed CI and curriculum-evidence runs at `3ac4342ed86726b13ccc4713c5282ad772d24b19` failed with zero jobs returned; root cause UNKNOWN. No latest-head passing check is claimed.
- Local GTP event coverage remains 0/23 PASS across detection, classification, handling, evidence, recovery, and governance. Independent reproduction and Lean refinement remain NOT PERFORMED / NOT IMPLEMENTED.
- PR #1121 remains open and draft; no merge or claim promotion.

## M14.21 — IMIA-ALR Rust evidence verifier cross-language repair (PR #1117)

- **Work item:** PR #1117, branch `fix/imia-alr-rust-format-ci`; latest inspected branch head `25df6cef305b9bf3c3e5d1093f39df5cfa519315` (code/CI implementation commits precede the final documentation-only commit).
- **Objective:** make the independently implemented Rust verifier accept only Python-produced ALR evidence bundles whose canonical digest, replay digests, ledger, synthetic markers, sample bindings and claim gate satisfy the shared contract.
- **Observed failures:** exact-head focused ALR run `52634754398` at code head `e4742d8857d34662390c8b40023a450e83d68219` passed Python ALR regressions and Rust tests/build, then failed `test_python_bundle_is_accepted_by_rust_verifier` with `bundle content digest mismatch`. Earlier pre-repair run `52632377063` failed Clippy on `unnecessary_map_or` and `collapsible_if`; those lint defects were repaired in `e4742d8857d34662390c8b40023a450e83d68219`, whose later three-language and IRRL runs passed.
- **Confirmed secondary mismatch:** `src/imia/alr_closed_loop.py` still used Python's default ASCII escaping for replay digests while the Rust verifier's digest path emitted UTF-8. The interop fixture now includes Unicode in the experiment title/objective and measurement name; replay canonicalization now uses `ensure_ascii=False`.
- **Numeric compatibility hypothesis:** the single prior `2.0`/Unicode known vector did not exercise Python's exponent-token and negative-zero serialization. Rust `serde_json` is now built with `arbitrary_precision` to retain original JSON number lexemes, and tests pin `1e-06`, `1e-07`, `1e+20`, `-0.0`, and Unicode. The end-to-end fixture now includes a `1e-7` uncertainty. This is a hypothesis-driven repair; it is NOT confirmed until the exact-head workflow passes.
- **Implementation commits:** `f31ff2c1ce0bbc5cc980b2b377aa477bcaff3ab3` (arbitrary-precision JSON numbers); `4d259fc8b9bdd0b877d2af8dbcc96cdd4781d9f4` (UTF-8 replay digest); `3cfdf2b46a3582aadbf8dc19e9544c10911bb0d8` (numeric adversarial vector); `9ce0739d5ed534facdf6662849dccaf9bf15dae4` (Unicode interop fixture); `1387b0830dec53aad0a250347aad314bb0e301e6` (exponent-form uncertainty fixture); `7c07d8a63dcac8c427ab5f0c5922e5c319d7a05d` (focused workflow branch trigger); `25df6cef305b9bf3c3e5d1093f39df5cfa519315` (scoped eventuality documentation).
- **Eventuality inventory:** `docs/ALR_RUST_EVIDENCE_VERIFIER.md` records local ALR-JSON conditions, test oracles, and explicit NOT_IMPLEMENTED boundaries. Local labels are not E001-E160 assignments; canonical taxonomy mapping remains UNCLASSIFIED pending review. ResearchEventStore, CampaignEvidenceRegistry, and TECT-X remain the authoritative event, reproduction, and governance components.
- **Verification:** at the time of the last poll, focused ALR run `52639811356` and the aggregate three-language, IRRL, receipt-verifier and other PR checks were queued at source head `7c07d8a63dcac8c427ab5f0c5922e5c319d7a05d`. The subsequent `25df6cef...` commit changes documentation only and has no verified run yet. No final-head test/Clippy/interoperability pass is claimed.
- **Independent reproduction:** NOT PERFORMED. **Formal proof:** NOT CLAIMED; a serializer test suite is not a proof of cross-language implementation refinement.
- **Residual risks:** PR branch is 21 commits ahead and 34 behind current main at last comparison; reconcile ancestry before merge. Stateless verifier does not own durable event persistence, crash/resource recovery, origin authentication, TECT-X authorization, or independent reproduction. Generic push CI and curriculum-evidence runs previously failed with no jobs exposed; classify UNKNOWN/UNCLASSIFIED, not as code failures or passes.
- **Disposition:** IN PROGRESS / BLOCKED on exact-head focused ALR, Rust format/tests/Clippy, applicable aggregate checks, and branch-base reconciliation. Do not merge or mark this module complete until those gates are evidenced.

## R25-23 — executable Rust Serde JSON-byte to bounded Lean decoder (IMPLEMENTED; exact-head verification pending)

- **New Lean executable:** `formal/lean/IMIA/Complexity/DRATWireJsonDecoder.lean` parses actual JSON text using Lean 4.37.1 `Json.parse`, requires a top-level array and exact record keys `kind`, `clause`, and `line`, maps only the Rust Serde enum spellings `Add`/`Delete`, and rejects missing/extra fields, duplicate object keys, wrong types, non-integral numbers, and unknown tags.
- **Bounded semantic handoff:** parsed integer fields are converted to the existing `WireDRATRecord` and passed to `decodeWireRecordsWithin 3`; this reuses the signed-i64, nonzero-literal, and DIMACS-variable-bound checks rather than creating a parallel decoder.
- **Positive fixture:** reads the exact shared bytes at `rust/imia-cnf/tests/fixtures/drat_records.v1.json`; runtime assertions pin all six records, Add/Delete identity, ordered literal clauses, and source lines 2–7.
- **Negative fixture corpus:** 23 JSON inputs cover malformed JSON, wrong top-level shape, missing/extra/duplicate keys, wrong types, unsupported tags, decimal/exponent integers, zero/out-of-bound literals, signed-i64 minimum/overflow, zero/negative/nonintegral/oversized source lines.
- **Workflow integration:** `three-language-assurance.yml` runs the Lean JSON-byte executable after aggregate `lake build IMIA`; `rust-cnf.yml` is triggered by the Lean decoder change and runs the Rust serializer fixture test. A focused `drat-json-lean-bridge.yml` is also included.
- **Implementation commits on the mainline-based follow-up branch:** Lean decoder `629288751ba2402d1f29df5317ed3e70909aa1f3`; focused workflow `da0c7f5e505d748b1df9a2f8484062bb7c79b61f`; three-language integration `da45b39f40a2f469b0af7ff8512af9efa9e598ec`; Rust CNF trigger `0f3c76d6f28a0419414e398e4763e29d8012a6ad`; specification `1e2d95c9edeac8b7a95282482db365796ffa9be6`.
- **Verification:** the earlier three-language run `52631760876` was still in progress at last inspection; its Lean aggregate build had not completed and its JSON-byte execution step had not run. It is on the now-merged PR #1110 head lineage, not the mainline-based follow-up branch. The new PR's exact-head checks are pending.
- **Limit:** this establishes executable conformance on the pinned positive shared fixture and a negative Lean JSON parser corpus once the workflow passes. It does not prove all-input Rust parser/tokenizer/Serde refinement, CNF byte correspondence, database simulation, completion correspondence, general DRAT soundness, or P-vs-NP.
- **Independent reproduction:** NOT PERFORMED for R25-23.

### R25-23 observed executable-entry failure and correction

- **Observed run:** three-language assurance run `52631760876`, Lean job `162871628870`, step `Execute Rust shared DRAT JSON fixture in Lean`, failed with `(interpreter) unknown declaration 'main'`. The aggregate `lake build IMIA` step had already passed; subsequent axiom and adversarial steps were skipped because the script invocation failed.
- **Root cause:** the executable declaration was nested inside namespace `IMIA.Complexity.DRAT`, while `lean --run` resolves a root-level `main` entry point.
- **Correction:** commit `817eb6a7f9bb0726270fb4d63009b9f01e6c7364` closes the namespace before declaring global `main` and uses fully qualified decoder/test references. No parser acceptance rule or formal decoder semantics changed.
- **Disposition:** harness integration defect corrected in source; exact-head rerun is still required. The old run remains FAILED and is not overwritten or promoted. Independent reproduction remains NOT PERFORMED.


## PR #1130 — GTP-03–GTP-07 eventuality-aware repair (IN PROGRESS)

- **Branch / initial head:** `feat/gtp-03-07-parallel-engine-slice`, initially inspected at `4351f5608571dcfe91e5873b274f1cf085d022b5`; consult the live PR for the final head.
- **Observed failures:** focused GTP workflow runs `52647841810` and `52647843670` stopped at Ruff (TRY004, BLE001, I001). Aggregate run `52647843515` executed the Python suite and exposed a single GTP test-oracle failure: a one-candidate stream was expected to be LIMIT_REACHED even though it was exhausted exactly at a one-candidate budget (2,667 passed, 41 skipped, 35 subtests passed, 1 failed).
- **Repair:** retain correct stream-aware EXHAUSTED/LIMIT_REACHED semantics; correct the test with distinct exact-exhaustion and over-budget fixtures. Record stream and verifier exceptions; reject malformed/unserializable verifier evidence; verify lemma digests on retrieval and reject duplicate/tampered records. Add boundary/adversarial tests and a component-scoped eventuality matrix/catalog/schema.
- **Governance boundary:** no ProofRegistry mutation or claim promotion. GTP-06 is not an independent Lean kernel; finite GTP-04 results do not establish universal claims; durable event, reproduction, and claim governance remain with existing authoritative services.
- **Verification status:** exact-head repair CI is pending; no independent reproduction or formal proof is claimed. Earlier failed runs remain preserved as failures.
- **Residual TGA-Ω gaps:** durable event history, crash/restart recovery, cancellation/resource limits, concurrency, trusted provenance, independent Lean replay, TECT-X authorization, and canonical eventuality taxonomy mapping remain unimplemented or pending.
- **Disposition:** IN PROGRESS; PR remains draft and unmerged until exact-head acceptance and stacked-base reconciliation.


### PR #1130 verification addendum

- **Implementation/CI-wiring head before this addendum:** `e530ca30fc98c010727ec425f57428fad09404bc`.
- GTP focused runs `52649450041` and `52649452563`, M51 run `52649452791`, and ResearchOS integration run `52649452601` were queued at last observation; no completed job result was available. Generic CI `52649447079` and curriculum evidence `52649448507` failed with zero jobs exposed and remain UNKNOWN/UNCLASSIFIED.
- The GTP eventuality catalog and schema were authored; all event test statuses remain NOT_TESTED pending a completed exact-head run. The single explicitly NOT_IMPLEMENTED lifecycle event remains outside this stateless component slice.
- PR #1124 remains open/draft, so PR #1130 is a stacked dependent change. Do not merge #1130 until #1124 is resolved, the base is updated, and all exact-head checks are rerun.


### PR #1130 branch ancestry and curriculum reconciliation

- At the latest ancestry inspection, PR #1130 branch head was `9d6f1f1fe0e5ce3770b8d629091962031f9ad455`; stacked base PR #1124 had advanced to `2861cd7e42fe75c9dfaa1abd5d5f0b2e71445ed4`.
- GitHub comparison reported 46 commits ahead, 3 behind, and `mergeable=false`. The base changes touch GTP-02 binding implementation/tests and the cumulative curriculum. The base's GTP-02 repair-cycle curriculum entry was synchronized into PR #1130's curriculum; this does not create the required merge ancestry.
- No available repository operation in this workflow completed a rebase or merge of the base branch into PR #1130. Keep the PR draft and unmerged until the branch ancestry is reconciled and all exact-head checks are rerun.


### PR #1130 — GTP-03–GTP-07 repair evidence update

- Latest inspected PR head: `76ed1f7dc64ea89b59052cf8c300e9eebe890d1a`.
- Exact failed workflow evidence: GTP focused run `52651026570` failed Ruff on TRY004 and missing Path/json/jsonschema imports. Aggregate M51 run `52651026523` had 2,689 passed, 41 skipped, 35 subtests passed, and one failure in the GTP catalog/schema test due to missing Path import.
- Repair commits `24ec613276dcae5f1a44d40cbe967307320fe36d`, `d4ff5b3c192a543c3b42a94e0ad40a31a1711b49`, `c53d053581334497709d33e22465cc750ec7be2b`, and `76ed1f7dc64ea89b59052cf8c300e9eebe890d1a` address the exception classification, missing imports, regression coverage, and UEE six-dimension crosswalk.
- Nine exact-head checks were queued at the last poll. No repaired-head pass claimed. Independent reproduction NOT PERFORMED; formal proof / independent Lean kernel NOT IMPLEMENTED.
- UEE six-dimension mapping documented; no E001–E160 taxonomy or 960 obligations claimed. Canonical event registry, durable event store, recovery, and governance integration remain pending.
- GitHub reported PR #1130 mergeable=true at the latest inspection; it remains stacked on PR #1124 and draft. Do not merge before the base PR's acceptance and all dependent exact-head checks are satisfied.


## ALR-07 — durable structured verifier rejection journal (IMPLEMENTED; verification pending)

- **PR / head:** PR #1131, exact head `17ca82ba7298605dddf815bbc3a199173a6a0677`.
- **Foundation inspected:** main already contains `rust/independent_review/src/alr_evidence.rs`, `verify-alr-evidence`, Python `alr_evidence.py`, cross-language smoke tests, and the ALR EventJournal adapter. The new work extends the existing journal adapter only.
- **Failure model:** structured rejection receipt binds occurrence ID, local event ID, rejection code, exact input digest, diagnostic digest, timestamp, source component, and optional commit. It appends CREATED then INVALID; final record is FAILED and governance pending.
- **Unknown-event handling:** preserve raw local label in event type, normalize local catch-all to ALR-EVT-015, retain canonical event_id=UNCLASSIFIED. No automatic canonical taxonomy mapping or evidence promotion.
- **Tests:** normal rejection, unknown local ID, and malformed digest rejected before write. Runtime verifier CLI invocation and interruption-between-appends recovery are not yet implemented.
- **CI evidence:** focused ALR run 52648807645 and generic CI run 52648809182 both concluded FAILURE; both returned zero job records. Cause UNKNOWN / UNCLASSIFIED; no source root cause inferred. Exact-head PASS NOT EVIDENCED.
- **Independent reproduction:** NOT PERFORMED.
- **Disposition:** implementation present; verification and CLI wiring pending. The two appends are not atomic; a CREATED-only partial occurrence must be preserved and handled by linked recovery, never rewritten in place.


## 10. Clay curriculum integration — implementation branch

The 36-week Clay-focused curriculum is added in [CLAY_CURRICULUM_36_WEEK.md](CLAY_CURRICULUM_36_WEEK.md), with its machine-readable register and schema in [CLAY_CURRICULUM.json](CLAY_CURRICULUM.json) and [CLAY_CURRICULUM.schema.json](CLAY_CURRICULUM.schema.json). It organizes ten work packages, twelve milestones, the structured TGA-Ω gap vector, equality/separation/intermediate theorem routes, and TECT-X G0–G6 evidence gates.

This is a curriculum and research-architecture integration, not a new mathematical result. It deliberately reuses the existing claim register, proof-obligation graph, evidence protocol, Paper1 ledgers, and Lean reduction interface. The Lean interface remains abstract: it does not itself formalize a concrete TM cost model, SAT encoding, or Cook–Levin theorem. The equality and separation targets remain OPEN; no algorithm, unrestricted lower bound, independent reproduction, or Clay resolution is asserted. Regression coverage is in `tests/test_p_vs_np_clay_curriculum.py`.

**Implementation disposition:** added on branch `research/p-vs-np-clay-curriculum`; awaiting exact-head CI and review. No claim state or existing obligation is promoted by this curriculum.


## PR #1278 — IMIA Ω∞ EQ-01 combinatorial proof repair (IN PROGRESS)

- **Repository / branch:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, `research/navier-stokes-eq01-lean-combinatorics`; base `main`.
- **Observed head before the latest repair:** `26927b97340881dc25a9a3db159a443ef1e69028`. The latest source/test commits are `38b6612b3c2aa877aa5eefb468bb141a86ce42be` and `babc5aa3e41d7a55fd684e0531e52f17e6f6555a`; exact-head CI for the latter is required before acceptance.
- **Original failures preserved:** the first typed-binder repair still failed Lean sigma projection inference; the subsequent inverse-witness type annotation still failed because the hand-written equivalence's `left_inv`/`right_inv` proof goals had no binders (`introN` errors at Combinatorics.lean:21 and :25). These are failed hypotheses, not successful repairs.
- **Root cause refinement:** hand-constructing a dependent sigma equivalence introduced avoidable elaboration and proof obligations. The diagnostic artifact from canonical-coefficients run `53138752442` (artifact `18401103935`) and three-language run `53138752413` (artifact `18401431503`) retained the Lean failure. The three-language Python and Rust jobs passed; its Lean job failed. E14's deterministic controller failed after the aggregate Lean build failure. Main CI's Python/Rust and independent SymPy/GUDHI jobs passed; Lean formal check was still running at last observation.
- **Corrective hypothesis:** commit `38b6612b3c2aa877aa5eefb468bb141a86ce42be` replaces the hand-written equivalence with Mathlib's `Equiv.sigmaFiberEquiv i`, the library equivalence for the total space of fibers. Commit `babc5aa3e41d7a55fd684e0531e52f17e6f6555a` adds a regression asserting this canonical construction is used. This is not validated until exact-head Lean CI passes.
- **Canonical eventualities:** E073 (Lean compilation fails), E074 (Lean theorem incomplete), E077 (dependency version differs), E104 (workflow runs on stale commit), E135 (proof relies on an unstated assumption), E136 (proof has a logical gap), and E143 (formal theorem proves only a restricted case). Reuse `research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json`, `UNIVERSAL_EVENTUALITY_REGISTRY.json`, and `EVENT_SCHEMA.json`; do not fork E001–E160 or claim catalog presence equals event coverage. Newly observed compiler/elaboration variants remain attached to E073 unless taxonomy review approves a distinct canonical event. Unknown future event labels must remain UNCLASSIFIED and block promotion.
- **Lifecycle / evidence disposition:** failed builds and diagnostics are retained as negative evidence. The current candidate source remains BUILD_PENDING until exact-head CI. TECT-X remains BLOCKED; theorem acceptance NOT_ACCEPTED; independent mathematical review and independent reproduction NOT_PERFORMED. No Navier–Stokes theorem result is claimed.
- **Scope and residual TGA-Ω gaps:** this lemma counts coordinate occurrences in an already supplied finite tuple. It does not realize every multi-index, prove mixed-partial symmetry, discharge the half-space boundary obligation, prove the derivative norm equivalence, or resolve Navier–Stokes. Automated durable event-store emission and recovery replay for this compiler failure class are not demonstrated by these CI artifacts; recovery coverage remains NOT_TESTED.
- **Next action:** inspect exact-head Lean logs/artifacts for `babc5aa3e41d7a55fd684e0531e52f17e6f6555a`; repair only from the resulting diagnostic, rerun all required workflows, then update coverage and TGA-Ω from evidence. No merge before all acceptance gates pass.



### PR #1278 Ω∞ addendum — branch reconciliation and unclassified CI anomaly

- **Mainline reconciliation:** merge commit `c07a5d0ebaef315ad277cb75eea8e312e6a0f9f0` brings the latest mainline changes into the repair branch. GitHub compare reports the branch ahead of main and zero commits behind; PR metadata reports mergeable=true. This is branch reconciliation only, not PR merge.
- **Unknown event record:** curriculum-evidence run `53139617240` on commit `76c117dcf4535c12054247b8f0be80bacd6c7ff3` concluded FAILURE, while the Actions Jobs API returned `total_count=0` and no job diagnostics. No source or infrastructure cause is inferred. A versioned occurrence record is stored at `research/navier-stokes/wp01-eq01-ci-unclassified-events.json` with `event_id=UNCLASSIFIED`, local scope `PR1278-CI-UNKNOWN-001`, investigation_required=true, verification UNVERIFIED, and governance DEFER. A regression validates the record against the existing canonical `EVENT_SCHEMA.json`. This Git-versioned record is not represented as a ResearchEventStore append; persistent runtime event-store integration remains a gap.
- **Canonical event mapping:** E073, E074, E077, E104, and E143 are PARTIALLY_MAPPED to the EQ-01/CI components in the existing `UNIVERSAL_EVENTUALITY_REGISTRY.json`. All six coverage dimensions remain NOT_IMPLEMENTED for each mapped event. E077 references the actual pinned declarations `formal/lean/lakefile.lean` and `formal/lean/lean-toolchain`; no dependency drift is asserted.
- **Formal API check:** the pinned Lean toolchain is `leanprover/lean4:v4.37.1`; `formal/lean/lakefile.lean` pins Mathlib v4.37.1. The pinned Mathlib source contains `Equiv.sigmaFiberEquiv`. This confirms API availability, not that the EQ-01 theorem compiles.
- **Current implementation lineage:** latest implementation/registry correction before this addendum is `e28273b6138286b4ae714dbda9ed728cd62f842d`; the final documentation commit changes the exact head again and requires fresh exact-head CI.
- **Assurance:** the candidate theorem remains BUILD_PENDING until the final-head Lean build passes. TECT-X BLOCKED; theorem acceptance NOT_ACCEPTED; independent mathematical review and independent reproduction NOT_PERFORMED. No Navier–Stokes result is claimed.
