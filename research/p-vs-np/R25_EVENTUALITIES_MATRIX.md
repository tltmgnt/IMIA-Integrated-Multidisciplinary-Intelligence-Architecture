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

| Event ID | Trigger | Expected response | Evidence / disposition |
|---|---|---|---|
| R25-16-01 | Rust byte fixture contains literal backslash-plus-n characters rather than newline bytes | Fixture must fail to represent physical records; correct bytes, preserve validator | Observed in prior test source; corrected in aa1ad663 |
| R25-16-02 | Test file has a rustfmt-only layout defect | Formatting gate fails; tests remain unexecuted and status is not promoted | Observed at aa1ad663; exact line corrected in 23141896 |
| R25-16-03 | Positive or negative literal exceeds declared variable count | Reject before semantic checking; never relax validator | Regression tests retained; exact-head Rust tests passed at 23141896 |
| R25-16-04 | Typed-record schema accepts zero literal, unknown operation, missing provenance, invalid line, extra field, or wrong type | JSON Schema validator rejects malformed wire record | Executable Python schema validator added in d916781b; final-head run pending |
| R25-16-05 | PR workflow SHA differs from PR source head SHA | Manifest records both and binds tested source to PR head | Manifest hardening added in ca6c52a5; escaped expressions corrected in dc8131a; tool version and full evidence-file hashes recorded in 4fb6446; final-head run pending |
| R25-16-06 | Formatting fails before test/lint steps | Record skipped downstream gates as skipped, not pass | Earlier failed jobs preserved; final manifest records per-step outcomes |
| R25-16-07 | Pinned reference build or comparison fails | Preserve exact inputs, checker identity, exit status, diagnostics; quarantine mismatch | Existing DRAT assurance workflow; final-head run pending |
| R25-16-08 | Lean fixture exporter succeeds but Rust bridge fails | Preserve both outcomes; do not call bridge successful | Existing Lean-to-Rust bridge workflow; final-head run pending |
| R25-16-09 | Fresh-runner reproduction passes only finite corpora | Record bounded reproduction scope; no formal theorem promotion | E19 finite-corpus run passed at 23141896; final-head rerun pending |
| R25-16-10 | Schema or test changes after a successful run | Invalidate exact-head evidence and rerun affected gates | Applied: all 23141896 evidence is stale for ca6c52a5 |

**Coverage rule:** this is a scoped, identified inventory for the R25-16 typed-record contract, not an exhaustive catalog of all future DRAT events. Events 04–10 require final-head reruns before their statuses can be promoted.


## R25-16 shared wire-fixture follow-up — post-merge assurance review

- **Merged increment:** PR #1081, head `4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424`, merge commit `cfd84255f57a7b9a02ea0bf43883e286f90a8892`. PR #1081 locks the typed-record representation; it does not close byte-to-Lean refinement.
- **Exact PR-head evidence:** DRAT assurance run `52573123787` completed successfully. Rust formatting, 154 library tests, Clippy, typed-record JSON Schema validation, and the pinned reference build passed. The Rust test and Python schema validator were separate positive examples at that head; this follow-up joins them with one shared fixture.
- **Independent differential evidence:** pinned `drat-trim` source `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`, binary SHA-256 `0d87ba41f2bbb8ab6901a7d8067e18d3e4cbd6dcaf49f4d3e52aa35464ca33f2`; C++17 binary SHA-256 `fbe9372525c23b174f09cecbe812e2e9ec228fd431c11e6b4a92d6d54ee09502`; Rust binary SHA-256 `36461b87b680f020e292e6fd4073171aaabf2c4e3dfd1ffd60fbf6c8182be3d4`.
- **Disagreement retained:** the three-checker corpus records the trailing-record-after-terminal-empty case as a profile difference: Rust's strict `verify-drat` rejects a semantic suffix; C++17 and pinned DRAT-trim accept/ignore it. This is not majority-voted away. The bounded Rust profile is stricter than the reference behavior for this case; broad DRAT compatibility remains unclaimed.
- **Deletion evidence boundary:** four R25 deletion probes remain `PENDING_REVIEW_NO_EXPECTED_VERDICT`; DRAT-trim was run in forward `-f` mode while Rust/C++ used default modes. Their observations are not mode-equivalent normative verdicts and do not freeze deletion semantics.
- **Post-merge workflow anomaly:** push runs `52573898989` (CI) and `52573901029` (Curriculum Evidence Intake) ended `failure` with zero jobs and no downloadable job logs. The trigger event is recorded as UNCLASSIFIED workflow-start failure; cause is UNKNOWN. Other merge-commit checks exposed 13 check runs, all successful, including Rust CNF tests/lint, C++17 DRAT differential/sanitizers, real Lean replay, and Lean-generated CNF-to-Rust fixtures. A green subset does not erase the two no-job failures.
- **Follow-up implementation in this branch:** a single shared JSON fixture is now consumed by the Rust serializer regression and the Python JSON Schema validator. The Rust test compares pretty-serialized bytes exactly; the Python validator validates the same file and retains six malformed negative examples. This closes the disconnected-positive-fixture gap only after exact-head CI passes.
- **Still open:** Lean does not decode this JSON fixture into `ConcreteDRATRecord`; B16-01 through B16-10 remain open except for the conditional typed-record-to-`DRATStep` semantic theorem already present. R25-14 formal soundness, R25-15 RAT preservation, R25-17 manifest integrity, R25-18 minimization, and R25-19 independent reproduction remain separately governed.
- **Governance:** UNDER REVIEW. No DRAT soundness, Rust-to-Lean refinement, full profile conformance, or P-vs-NP claim is promoted.


### R25-21 — Workflow run fails before job creation

- **Trigger:** a push or pull-request workflow run reaches a terminal `failure` conclusion while the Actions API reports zero jobs.
- **Preconditions:** the workflow run has an exact head SHA, workflow ID/name, event type, run ID, and attempt; the job listing is queried after the run is terminal.
- **Expected behavior:** classify as `UNCLASSIFIED_WORKFLOW_START_FAILURE` until runner/service/workflow-definition evidence identifies a narrower cause. Do not infer that tests ran, passed, or failed.
- **Required response:** preserve run metadata, exact head, workflow file revision, API response, and any available check-run or artifact metadata; block any acceptance gate that depends on the absent workflow.
- **Proposed transition:** `EXECUTING → ERROR → QUARANTINED`; only an evidenced retry or root-cause repair may create a new linked attempt.
- **Evidence required:** workflow run ID and attempt, exact commit SHA, event, workflow path and blob SHA, terminal conclusion, zero-job response, log/artifact availability, and retry lineage.
- **Failure response:** if logs and job records are unavailable, record root cause as `UNKNOWN`; do not synthesize a job result or mark the workflow NOT_APPLICABLE.
- **Recovery path:** inspect workflow syntax and trigger/condition configuration; retry through a supported workflow trigger only after preserving the original run; compare new run IDs and exact head. A retry never overwrites the original failure.
- **Terminal disposition:** `INCONCLUSIVE` pending an evidenced cause and successful exact-head rerun.
- **Applicable test:** CI/API integration test for terminal workflow runs with zero jobs, missing logs, and no artifacts; exact-hosted run inspection.
- **Governance requirement:** no dependent acceptance or evidence promotion while this event is unresolved. Keep the failure visible in the continuity register and curriculum.
- **Observed instance:** merge-commit push runs `52573898989` (`.github/workflows/ci.yml`) and `52573901029` (`.github/workflows/curriculum-evidence.yml`) at `cfd84255f57a7b9a02ea0bf43883e286f90a8892`; both failed with zero jobs and no downloadable job logs. Root cause UNKNOWN. This local R25 identifier is not a canonical E001–E160 mapping.
