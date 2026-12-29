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
| R25-16 | Byte/model bridge | Any claim connecting byte parser to formal semantics has an explicit proof or is marked unverified | Refinement proof or documented trust boundary | IN PROGRESS — specification implemented; decoder/refinement proof pending |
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


### R25-11 / E18 follow-up failure analysis

- The pre-repair strict job failed because the truncated-proof case had no unique pinned DRAT-trim status marker. Rust and C++ rejected it. The runner previously forced all outcomes to a Boolean and treated null as failure even when the reference was explicitly inconclusive.
- The runner now supports a per-checker expected-outcome map, including drat_trim: null, without mapping process errors to rejection. A regression test ensures an expected inconclusive result is accepted while an unexpected inconclusive result remains a failure.
- The old present-clause-deletion fixture had an already contradictory unit pair, allowing a trivial-UNSAT shortcut. It is replaced by a four-clause, two-variable core where deleting a required source clause makes the terminal empty-clause claim invalid.
- E18 uses pinned DRAT-trim's ordinary backward-checking mode. R25's forward -f probes remain separately labeled observational evidence and are not treated as same-mode differential results.
- Status remains IN PROGRESS until exact-head CI and artifacts are inspected; no deletion rule is frozen by this repair.


- Mode-specific clarification: the no-marker truncated-proof observation was obtained under the prior forward (-f) E18 invocation. The E18 runner now uses the default backward-checking mode and the 15-case corpus; its pinned-reference expectation is explicit rejection. The forward-mode R25 probes remain separate. The per-checker outcome map still supports INCONCLUSIVE where a fixture genuinely produces no unique status marker, but no such expectation is inferred from the prior forward-mode run for the default E18 profile.


### R25-11 hosted-artifact fixture correction

The first hosted E19 artifact's E18 corpus passed 15/15, but inspection of the four extra R25 probes found all source formulas had complementary unit clauses. DRAT-trim reported the initial-formula shortcut, so those four observations do not test deletion semantics and must not be counted as R25 evidence. The runner now uses a duplicated non-unit clause with a deletion-sensitive RUP addition, plus a unit-deletion witness without complementary units and with an independent non-unit-propagation core. New regression tests guard against the shortcut. R25-11 remains IN PROGRESS until the corrected exact-head artifact is reviewed.


### R25-11 probe fixture audit

- The first E19 artifact contained four R25 probes whose source formulas included contradictory units. All four were accepted, but the reference could short-circuit on source UNSAT; these outcomes do not adjudicate deletion semantics.
- Replaced the duplicate-clause probes with a non-unit-propagation four-clause UNSAT core plus two copies of one essential clause. One deletion preserves UNSAT; deleting both removes the essential clause and makes the source satisfiable.
- Replaced the unit-deletion probe with a source unit that activates a conditional four-clause UNSAT core. Removing that unit makes the source satisfiable; the proof then attempts to re-add the unit and derive a contradiction.
- Added Python regression guards to ensure the duplicate probe contains no unit clauses and exactly two copies of the essential clause, and that the unit probe has only the intended source unit plus non-unit conditional clauses.
- Corrected R25 probe execution and independent E19 artifact inspection remain pending on the new exact head. R25-11 remains IN PROGRESS.


### R25-11 evidence-validator hardening

The fresh-runner evidence validator previously checked E17/E18 expected cases, E23, E24, and the artifact manifest, but did not validate the separate `r25_deletion_probes` collection. It now requires the four named probes in order, binds each CNF/proof digest to the committed fixture definitions, verifies checker-mode metadata and pending adjudication status, decodes retained stdout/stderr bytes, recomputes their SHA-256 digests and previews, and cross-checks observed verdicts against the raw reference status line and Rust/C++ exit codes. Adversarial self-tests reject missing probes, substituted fixture hashes, altered raw output, and premature status promotion. This is evidence-integrity validation only; it does not assign expected R25 outcomes. R25-11 remains IN PROGRESS pending exact-head hosted execution and artifact review.


### R25-11 observed outcomes — prior exact head

The E19 hosted run on head `382ed740805018250e84a62dc7c5c9a6d6f0be88` completed successfully and produced an artifact whose `SHA256SUMS` entries all verified. I inspected the four R25 raw records and independently recomputed each stdout/stderr SHA-256 from its base64 bytes:

| Probe | DRAT-trim `-f` | C++17 default | Rust default | Observation |
|---|---:|---:|---:|---|
| Delete one duplicate | accept | accept | accept | One duplicate remains; C++/Rust each report one deletion |
| Delete both duplicates | reject | reject | reject | The subsequent unit addition is neither RUP nor RAT |
| Delete three times | reject | reject | reject | Third deletion is absent; subsequent unit addition is rejected |
| Delete source unit | accept | accept | accept | C++/Rust each report one ignored unit deletion |

The reference logs show forward verification entering the proof/core path (rather than an initial-formula shortcut). This is fixture-level observational agreement only: DRAT-trim was invoked in `-f` mode while Rust/C++ used their default mode. The artifact predates the R25-aware validator commit, so its R25 records are manually checksum-checked here but are not yet evidence that the new validator passes. R25-11 remains IN PROGRESS pending fresh exact-head CI and artifact validation.


### R25-11 regression correction — exact head b1d01c9

The fresh exact-head run exposed a defect in the Rust regression fixture, not in the production verifier: the delete-once test deleted one duplicate from a non-unit-propagation UNSAT core and then attempted to add the empty clause immediately. The verifier correctly rejected that addition as neither RUP nor RAT (`line 2`). The corresponding R25 probe already used the required proof sequence `1 0; -1 0; 0`. The Rust regression now uses the same proof sequence, so the test actually checks duplicate multiplicity while deriving the contradiction through valid proof steps. The same CI run also found two rustfmt-only layout differences in this test block; those were corrected without weakening checks. New exact-head CI remains pending.


### PR #1023 / Ω∞ exact-head follow-up — duplicate-deletion witness

- Baseline head inspected: `dd947d89fbd15b9e5f1c97d639af7f01f7f19c8d`; PR #1023 remains open and draft.
- Exact hosted failures: the Rust assurance, strict C++/Rust differential, Rust CNF, and Lean-generated CNF workflows all failed at the same Rust regression, `deleting_duplicate_source_clause_preserves_multiplicity_and_core_soundness`. The failure was not a checker disagreement: the test removed one duplicate and immediately added the empty clause, which was not RUP/RAT at that proof prefix.
- Repair commit: `3c0a21033976730eae7806e40f891e81d81de2cc`. The witness now derives units `1` and `-1` after the deletion before adding the terminal empty clause. This tests the intended multiplicity property without weakening production acceptance rules.
- Hosted job results at baseline: registry-contract passed; sanitizer, C++ unit/adversarial, C++/Rust differential, pinned-reference corpus, and several Lean/M51 checks passed; three Rust test jobs failed on the shared regression above. A passing earlier workflow does not supersede these exact-head failures.
- Current status: repair committed; exact repair-head CI and the hardened R25-aware evidence validator remain pending. R25-11 is not complete, and no normative deletion semantics or mathematical claim is promoted.

### R25-14 initial formal slice — deletion preservation

- Added `formal/lean/IMIA/Complexity/DRATDeletionSoundness.lean` with a single-occurrence clause deletion operation and a theorem that deletion preserves satisfiability in the forward direction.
- Added the module to the aggregate `formal/lean/IMIA.lean` import target.
- The implementation is a partial formal-soundness component only. R25-14 remains PENDING until the pinned Lean build, theorem/assumption audit, and broader RUP/RAT/sequence obligations are verified.
- R25-16 remains PENDING: no byte-parser-to-Lean or Rust-to-Lean refinement theorem is supplied by this change.
- See `R25_14_DELETION_SOUNDNESS.md` for the bounded theorem contract and verification ledger.

### R25-15 — RAT satisfiability-preservation obligation

- Existing Lean definitions cover pivot assignment, RAT resolvents, RAT admissibility, and the fact that every RUP resolvent is satisfied by every model of the active database.
- Added `R25_15_RAT_PRESERVATION.md` with the target one-step theorem, five-part proof decomposition, exact multiset/filter edge cases, and verification gates.
- The central theorem `RAT D C p → Satisfiable D → Satisfiable (D ++ [C])` is **not yet proved**. R25-15 remains OPEN.
- No new axiom or `sorry` was added. No complete DRAT soundness or implementation-refinement claim is made.


## R25-16 — byte-to-model bridge specification increment

- Added `R25_16_BYTE_MODEL_BRIDGE.md` to define the concrete-to-abstract correspondence obligations between exact DIMACS/proof bytes, the Rust token/record parser, and the Lean `DRATStep` / `DRATSequence` model.
- The specification records the current profile identifiers (`imia-text-drat-bounded-v1`, `whitespace-token-records-v1`), lists ten proof obligations, sets the required refinement theorem shape, and defines an adversarial shared-byte corpus.
- This is a specification increment only. No decoder, parser behavior, Lean theorem, or Rust/C++ implementation has been changed.
- R25-16 remains IN PROGRESS. The existing Lean finite-sequence theorem remains abstract; no parser refinement or terminal-refutation theorem is claimed.
- Exact-head build and axiom-audit status for PR #1074 remains separate: the Lean build had not completed at the time this specification was prepared.


## R25-16 typed decoder implementation increment

- Added public typed Rust parser output `DratRecordKind` and `DratRecord`, retaining operation kind, ordered literal vector, and source line.
- Extracted the bounded grammar into `tokenize_drat` and incremental `decode_next_record`; the executable checker now consumes these typed records one at a time.
- Added `decode_drat_records` for full syntax decoding, explicitly separate from RUP/RAT semantic validation and completion adjudication.
- Added regression tests for multiline and same-line records, record order, literal order, line provenance, invalid UTF-8, out-of-range literals, duplicate/tautological clauses, truncation, and the terminal-empty suffix boundary.
- No Lean refinement theorem or CNF-byte decoder has been added. B16-02/B16-03 are only partially addressed at the executable parser boundary; formal correspondence remains unproved.
- Exact-head CI and independent reproduction are required before this increment is considered verified.


### R25-16 typed-record semantic bridge increment

- Added a Lean typed-record model with operation tag, ordered clause, and source-line provenance.
- Added a conditional transition relation: additions require a RUP or RAT witness; deletion requires the target clause to be active.
- Proved each admitted typed-record transition simulates the existing abstract `DRATStep`, and derived satisfiability preservation from the existing abstract theorem.
- This is not a parser-refinement theorem: no theorem yet relates exact Rust proof bytes or `decode_drat_records` output to the Lean typed record. The CNF decoder and completion/refutation bridge also remain open.
- Verification status: implementation committed on a draft branch; exact-head Lean build, axiom audit, and independent reproduction pending.


## R25-16 / PR #1081 — typed-record contract eventualities

| Event ID | Trigger | Expected response | Final evidence / disposition |
|---|---|---|---|
| R25-16-01 | Rust byte fixture contains literal backslash-plus-n characters rather than newline bytes | Correct fixture bytes; do not relax production validator | Observed and corrected in aa1ad663; typed-record integration tests passed on final head 4e7fa84 |
| R25-16-02 | Test file has a rustfmt-only layout defect | Formatting gate fails; downstream skipped checks stay skipped | Observed at aa1ad663; corrected in 23141896; final-head formatting passed in run 52573123787 |
| R25-16-03 | Positive or negative literal exceeds declared variable count | Reject before semantic checking | Both signs tested; typed-record tests and DRAT assurance passed on 4e7fa84 |
| R25-16-04 | Typed-record schema accepts zero literal, unknown operation, missing field, invalid line, extra field, or wrong type | Schema validator rejects malformed record | PASS: valid fixtures accepted and all six negative fixtures rejected in run 52573123787 |
| R25-16-05 | PR workflow SHA differs from PR source head SHA | Bind tested source to PR head and separately preserve workflow event SHA | PASS: manifest tested_commit_sha=4e7fa84; workflow_event_sha=6f447b29; run 52573123787; artifact 18166632004 |
| R25-16-06 | Formatting fails before tests/lint | Preserve failed formatting and downstream skipped states | Initial failure preserved; final-head format, tests, Clippy all passed |
| R25-16-07 | Pinned reference build or comparison fails | Preserve checker identity, exact inputs, diagnostics, and quarantine mismatches | PASS on bounded fixtures and E17/E18 corpora; pinned source commit 2e3b2dc0; C++17 run 52573124004 |
| R25-16-08 | Lean fixture exporter succeeds but Rust bridge fails | Preserve both outcomes; no silent promotion | PASS: Lean-to-Rust bridge run 52573123742; parser refinement remains unproved |
| R25-16-09 | Fresh-runner reproduction covers only finite corpora | Record bounded scope; do not promote theorem claims | PASS: E19 run 52573123757, E17 8, E18 15, E22 192, E23 128, E24 9, R25 probes 4; artifact 18166881395 |
| R25-16-10 | Schema/test/workflow changes after earlier successful run | Invalidate stale evidence and rerun final head | PASS: all final evidence above is bound to 4e7fa84; earlier heads are not reused |
| R25-16-11 | Rust serialization shape matches JSON Schema but not Lean parser semantics | Keep representation contract separate from parser refinement | Representation contract tested; byte-parser-to-Lean correspondence remains NOT PROVED |
| R25-16-12 | RUP/RAT/deletion fixture agreement is mistaken for general DRAT soundness | Restrict claim to finite corpus and named profile | Bounded agreement reproduced; general soundness and full profile conformance remain OPEN |

**Coverage boundary:** these 12 identified events are a scoped R25-16 contract matrix, not an exhaustive DRAT inventory. The repository's wider eventuality registry remains authoritative. This matrix does not establish six-dimension executable coverage for all DRAT events; unimplemented formal and semantic obligations remain explicitly open.

### R25-16-13 — terminal-empty suffix parsing and semantic boundary

| Field | Contract |
|---|---|
| Trigger | A proof contains a valid empty-clause addition followed by another record, or malformed/truncated trailing bytes. |
| Preconditions | The terminal empty clause has already been accepted as a valid RUP addition; suffix tokens remain in the same proof byte stream. |
| Expected behavior | Ignore the semantic effect of complete, well-formed suffix records; still reject malformed literals, out-of-range literals, duplicate/tautological clauses, and missing zero terminators. |
| Prior actual behavior | On exact PR #1081 head `4e7fa84`, pinned DRAT-trim and C++ accepted a valid suffix while Rust rejected it; C++ also accepted malformed trailing tokens while DRAT-trim and Rust rejected them. Follow-up exact-head evidence further shows pinned DRAT-trim accepts an unterminated numeric suffix that strict Rust and C++ reject. |
| Evidence | E19 run `52573123757`; C++ differential run `52573124004`; source inspection of the Rust parser, C++ checker, and E18 profile runner. |
| Required response | Rust and C++ syntax-decode suffix records without further RUP/RAT checks or database mutation. The corpus tests all-three acceptance of a valid in-range suffix and all-three rejection of a malformed nonnumeric suffix; it records the expected stricter-profile divergence for an unterminated numeric suffix (DRAT-trim accepts; Rust/C++ reject). |
| Failure / recovery | Preserve the raw mismatch, update expected outcomes only after source-backed profile review, add positive and negative regression fixtures, rerun all three implementations against identical bytes. |
| Governance | `FURTHER TESTING` until the follow-up exact-head workflows and independent artifact validate. Do not promote full DRAT conformance or soundness. |


### R25-16-14 — differential-fuzz oracle drift after parser policy change

| Field | Contract |
|---|---|
| Trigger | A parser behavior is intentionally corrected, but a seeded differential generator retains a pre-correction expected verdict. |
| Preconditions | Fuzz family, per-checker expected outcomes, and profile policy are versioned and traceable to the same contract revision. |
| Expected behavior | The generator's oracle is updated only after source-backed profile adjudication; raw historical outcomes remain preserved and a fresh exact-head run is required. |
| Actual finding | E19 run \`52576688704\` at commit \`4ae3d11068a93c3f70abd4c81e4ec1d077464881\` reported 23 E22 failures/192 cases. All 23 were valid trailing-record cases where the stale oracle expected Rust rejection but Rust, C++17, and pinned DRAT-trim all accepted. |
| Evidence | Artifact \`18166514356\`; E22 JSON SHA-256 \`bfb8feb062a3dd2332c84e1f1e9faea5ef8fa92f394fad378fb60da5ed801593\`; profile and continuity records. |
| Required response | Keep the historical failure immutable; update generator and tests to expect shared acceptance for valid suffix records; rerun E19 at the exact current PR head. |
| Recovery | If the rerun disagrees, preserve the counterexample and investigate parser semantics or fixture validity; never rewrite old evidence. |
| Governance | \`FURTHER TESTING\` until exact-head E19 and C++ workflows finish with all declared gates passing. |

## R25-16 shared Rust/Python fixture follow-up

- The PR #1081 Rust serializer regression and Python schema validator previously used separate positive examples. The follow-up introduces one fixture at `rust/imia-cnf/tests/fixtures/drat_records.v1.json`.
- Rust decodes actual mixed-CRLF proof bytes and compares its pretty-serialized output byte-for-byte with that fixture. Python validates the same fixture against the R25-16 Draft 2020-12 schema and retains six malformed negative examples plus two signed-i64 boundary violations.
- This closes the cross-tool positive-fixture disconnect only after the new branch's exact-head CI passes. It does not close Lean parsing or Rust-byte-to-Lean refinement.
- Exact-head hosted verification: PENDING. Governance: UNDER REVIEW.

### R25-21 — Workflow run fails before job creation

- **Trigger:** a push or pull-request workflow run reaches terminal `failure` while the Actions API reports zero jobs.
- **Preconditions:** exact head SHA, workflow identity/path, event, run ID and attempt are known; the run is terminal and the job list has been queried.
- **Expected behavior:** classify as `UNCLASSIFIED_WORKFLOW_START_FAILURE` until workflow-definition, runner or service evidence identifies a narrower cause. Do not infer that tests ran.
- **Required response:** preserve run metadata, exact head, workflow file revision, API response, and available check-run/artifact metadata; block dependent acceptance gates.
- **Proposed transition:** `EXECUTING → ERROR → QUARANTINED`; any retry is a new linked attempt.
- **Evidence required:** run ID/attempt, commit SHA, event, workflow path/blob SHA, terminal conclusion, zero-job response, log/artifact availability, and retry lineage.
- **Failure response:** when logs and jobs are unavailable, root cause remains `UNKNOWN`; do not synthesize a job result or mark the event NOT_APPLICABLE.
- **Recovery path:** inspect workflow syntax and trigger/condition configuration; retry only through a supported trigger after preserving the original run; compare new run IDs and exact head.
- **Terminal disposition:** `INCONCLUSIVE` until cause and successful exact-head rerun are evidenced.
- **Applicable test:** workflow/API integration test for terminal runs with zero jobs, missing logs, and absent artifacts; exact hosted run inspection.
- **Governance:** block dependent promotion while unresolved; preserve the event in the continuity register and curriculum.
- **Observed instance:** merge-commit push runs `52573898989` (`.github/workflows/ci.yml`) and `52573901029` (`.github/workflows/curriculum-evidence.yml`) at `cfd84255f57a7b9a02ea0bf43883e286f90a8892`; both failed with zero jobs and no downloadable job logs. Cause UNKNOWN. R25-21 is a local track ID, not a canonical E001–E160 mapping.


### R25-22 — Evidence manifest omits a newly introduced source fixture

- **Trigger:** a new shared fixture is added to the executable Rust/Python contract, but the exact-commit manifest's `source_files` list does not include it.
- **Preconditions:** the workflow claims to inventory relevant source/test/schema inputs; the new fixture is consumed by Rust and Python tests.
- **Expected behavior:** every source, test, schema, and fixture that can affect the declared contract is hashed in the exact-commit manifest.
- **Required response:** mark the manifest incomplete, identify the omitted path, update the manifest generator, and rerun exact-head CI. Do not reuse the earlier manifest as complete evidence.
- **Proposed transition:** `OUTCOME_CAPTURED → INTEGRITY_GAP → RECOVERY_REQUIRED`; after the corrected manifest is produced and independently hash-checked, create a new linked evidence record.
- **Evidence required:** prior manifest, its exact tested SHA, omitted path, workflow source revision, repair commit, new manifest, and recomputed file hash.
- **Failure response:** if any relevant path is missing or hash mismatch occurs, evidence integrity remains FAIL/INCONCLUSIVE and the acceptance gate is blocked.
- **Recovery path:** add the missing fixture path to `source_paths`, rerun the workflow at the new exact head, inspect the generated manifest, and recompute the fixture SHA-256 from the downloaded artifact or checked-out file.
- **Terminal disposition:** `RECOVERY_REQUIRED` for head `04e67e6a`; repaired in source at `92c62d4e`; new exact-head evidence pending.
- **Applicable test:** manifest regression asserting the fixture path exists in `source_files` and its recorded digest equals SHA-256 of the exact fixture bytes.
- **Governance:** prior run `52576247078` remains a valid test run for head `04e67e6a`, but its manifest is incomplete for the new fixture and must not be used as complete source provenance. All evidence for `92c62d4e` must be regenerated.


#### R25-22 source-inventory expansion

A second review found that adding only the shared fixture was insufficient: the fixed manifest list also omitted the DRAT assurance workflow definition, crate manifest, Rust `lib.rs` / CLI entry point / other crate modules, and the `assurance` path-dependency sources. The manifest generator now enumerates all files under `rust/imia-cnf/src/**`, `rust/imia-cnf/tests/**`, and `assurance/src/**`, and explicitly hashes the workflow, both Cargo manifests, schema, and Python validator. A generated `rust/imia-cnf/Cargo.lock` is included when present. The manifest also declares these inventory roots. This repair is source-implemented; exact-head regeneration and inspection remain PENDING.


The manifest also copies the Cargo-generated dependency lockfile into the retained artifact at `build-inputs/Cargo.lock` when present and records its source/artifact SHA-256 values. This preserves the resolved dependency graph rather than recording only the lockfile's transient workspace path.


### R25-23 — Shared wire integration test omitted from DRAT assurance gate

- **Trigger:** a new parser/serializer integration test exists, but the dedicated DRAT assurance workflow runs only library tests and therefore does not execute the new integration target.
- **Preconditions:** the test is a separate Cargo integration-test target and is intended to validate the shared fixture contract.
- **Expected behavior:** the DRAT assurance workflow runs the exact integration target and records its outcome as a required manifest gate.
- **Required response:** add a named step and explicit manifest outcome; a missing/ skipped step must keep final_status incomplete.
- **Proposed transition:** `PROPOSED → UNDER_REVIEW → SUPPORTED` only after exact-head hosted execution.
- **Evidence required:** exact workflow commit, job/step outcome, test output, and manifest field `typed_record_wire_tests`.
- **Failure response:** if the target does not run or its outcome is absent, do not mark the manifest PASS.
- **Recovery path:** run `cargo test --manifest-path rust/imia-cnf/Cargo.toml --test drat_record_wire_contract` in the DRAT workflow and include its outcome in the required-gate map.
- **Terminal disposition:** implementation added in commit `4fcab0e069931cdc4b2d7b869a948c9467105963`; exact-head verification pending.
- **Applicable test:** inspect final DRAT workflow logs and require the shared-fixture test result plus manifest outcome.
- **Governance:** this gate is required for PR #1086; prior Rust CNF companion success is related evidence but does not substitute for the dedicated DRAT assurance run.


### R25-21 / R25-22 / R25-23 executable coverage disposition

| Event | Detection | Classification | Handling | Evidence | Recovery | Governance |
|---|---|---|---|---|---|---|
| R25-21 zero-job workflow failure | OBSERVED manually in two hosted runs; automated detection NOT_IMPLEMENTED | UNCLASSIFIED disposition documented; root cause UNKNOWN | Manual inspection only; automated handling NOT_IMPLEMENTED | Run IDs and zero-job API results recorded | Retry procedure documented; automated recovery NOT_IMPLEMENTED | UNDER REVIEW; dependent acceptance remains blocked |
| R25-22 incomplete source inventory | OBSERVED by artifact inspection | Classified as provenance completeness defect | Source inventory generator expanded; exact-head validation pending | Earlier manifests retained; final complete manifest pending | Regenerate and inspect new artifact; automated recovery NOT_IMPLEMENTED | UNDER REVIEW |
| R25-23 omitted integration-test gate | OBSERVED by workflow-step audit | Classified as acceptance-gate omission | Dedicated named test step and required outcome added | Exact-head manifest outcome pending | Rerun workflow at current head | UNDER REVIEW |

No row above is PASS across all six dimensions. The workflow/API zero-job integration test, manifest source-inventory assertion, and exact-head execution of the new wire-test step remain NOT_TESTED until their current-head runs complete.

### R25-16 wire-representation refinement increment

- Added a Lean conversion from the already-decoded JSON wire fields to the semantic typed-record structure. It retains operation identity, ordered literals, and source-line provenance. The conversion rejects zero, `i64::MIN`, out-of-range signed values, and source line zero; the DIMACS-specific variable bound remains a separate context-dependent obligation.
- The wire schema previously admitted signed integers outside Rust's i64 parser range, including i64::MIN, which the decoder explicitly rejects. The schema now constrains literal values to the accepted nonzero signed-i64 interval; positive and negative boundary tests were added.
- This closes a concrete representation-contract mismatch, not the byte parser/model bridge. JSON byte parsing, Rust serializer correspondence, CNF decoding, database simulation, completion correspondence, and independent reproduction remain open.
- Exact-head Lean compilation and schema validation are pending. R25-16 remains IN PROGRESS.

## R25-16 wire-record representation fixtures

- Added `formal/lean/IMIA/Complexity/DRATWireRecordBridgeFixtures.lean` to the aggregate `IMIA` target.
- Kernel-checked finite examples pin Add/Delete identity, record ordering, literal ordering, source-line provenance, empty-clause handling, and fail-closed rejection of zero literals, zero source lines, and `i64::MIN`.
- These examples test the existing Lean field-level conversion function against the Rust wire contract's representative shapes. They do not parse the shared JSON fixture or prove Rust serde/tokenizer correspondence.
- B16-02/B16-03 remain open as general byte/token/record decoder refinement obligations; no row is promoted to complete by finite examples.
- Exact-head aggregate Lean build, axiom audit, and independent clean-checkout reproduction are pending.

## R25-16 refinement invariant increment

- Added recursive one-record/one-output definition for `decodeWireRecords`.
- Added `decodeWireRecords_length`: successful decoding preserves record cardinality.
- Added finite fixtures for a two-record decode and the empty sequence.
- This closes only the typed decoder's cardinality invariant; it does not close source-line projection, operation-tag correspondence, byte parsing, Rust decoder refinement, CNF database correspondence, or end-to-end checker soundness.
- Aggregate Lean build and independent reproduction remain pending.

### R25-17 — typed record provenance and operation preservation

- Added explicit `decodeWireKind` mapping for Add/Delete.
- Added record-local Lean theorems for source-line and operation preservation.
- Added collection-level `decodeWireRecords_sourceLines` and `decodeWireRecords_kinds` theorems, conditional on successful full decoding.
- Added mixed Add/Delete fixtures with nonconsecutive physical source lines.
- Scope is limited to the Lean typed-field boundary; Rust bytes/tokenizer/serde correspondence remains open.
- Exact-head Lean compilation, axiom audit, and independent clean-checkout reproduction are pending. R25-17 remains IN PROGRESS.

### R25-18 — ordered literal-sequence preservation

- Added `decodeWireRecord_clause`: successful record decoding returns exactly the ordered decoded wire clause.
- Added `decodeWireRecords_clauses`: successful collection decoding preserves the ordered per-record clause projection via `List.mapM`.
- Added mixed-sign and nontrivial-order Add/Delete fixtures, including exact variable-index and polarity outputs.
- This is a Lean typed-field theorem, not Rust byte/JSON/tokenizer/serde refinement.
- Separate general sign/index projection lemmas, exact-head Lean build, axiom audit, and independent reproduction remain outstanding. R25-18 is IMPLEMENTED / NOT YET VERIFIED.
