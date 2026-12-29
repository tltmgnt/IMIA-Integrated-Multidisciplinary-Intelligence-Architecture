# IMIA Ω∞ — Universal Eventuality Matrix: DRAT UNSAT Certificate Verification

**Scope:** PR #978, Rust DRAT checker in rust/imia-cnf  
**Baseline:** branch feat/drat-unsat-certificate-checker, inspected head 1b698ff2c265cf88c05cd69e3dc0d4f6e3948622  
**Status:** governing assurance plan; not evidence that every obligation is closed.

## 1. Purpose and boundary

This matrix defines the failure, detection, containment, recovery, and evidence obligations for accepting a DRAT refutation. It is reusable across IMIA repositories by replacing the system-specific contract while preserving the lifecycle and evidence fields.

A successful Rust run means only that this executable accepted a finite proof against exact input bytes under its implemented profile. It does not establish checker soundness by itself, solver correctness, a general SAT algorithm, or P vs NP.

## 2. Terminal states

| State | Meaning | Required behavior |
|---|---|---|
| VERIFIED_UNSAT | Complete proof accepted under a declared, tested profile | Emit source/proof hashes, checker version, profile, counts, and final-empty evidence |
| INVALID_INPUT | DIMACS syntax, semantics, or source identity invalid | Reject and identify input location where possible |
| INVALID_CERTIFICATE | Proof step violates parsing or RUP/RAT/deletion rules | Reject at first failing step; never emit VERIFIED |
| INCOMPLETE_PROOF | No valid final empty clause was derived | Reject as incomplete |
| RESOURCE_LIMIT | Time, memory, size, or step budget exceeded | Stop safely; never convert timeout into acceptance |
| INTERNAL_ERROR | Unexpected checker failure or invariant violation | Fail closed and preserve diagnostics |
| INDEPENDENT_DISAGREEMENT | Independent checker verdict differs | Quarantine result; no accepted UNSAT claim |
| FORMAL_ASSURANCE_PENDING | Executable result exists but formal correspondence remains open | Keep formal status separate from runtime verdict |

## 3. Eventuality lifecycle

Each obligation is eᵢ=(Pᵢ,Fᵢ,Dᵢ,Cᵢ,Rᵢ,Eᵢ):
- P: preconditions and assumptions.
- F: failure or semantic deviation.
- D: detection mechanism.
- C: containment preventing invalid acceptance.
- R: safe recovery or reproducible rerun.
- E: evidence artifact, test, log, hash, commit, and reviewer.

Statuses: OPEN, IMPLEMENTED_UNTESTED, TESTED_BOUNDED, INDEPENDENTLY_REPRODUCED, FORMALLY_PROVED, ACCEPTED, NOT_APPLICABLE. Code existence alone never closes an obligation.

## 4. Complete eventuality domains

### A. Input, identity, provenance (IN)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| IN-01 | Source bytes substituted after approval | Hash raw bytes before parsing; reject digest mismatch | Mutation test and exact digest |
| IN-02 | Invalid UTF-8 or malformed DIMACS header | Strict parser; reject | Positive/negative parser corpus |
| IN-03 | Header variable/clause counts disagree with body | Validate counts and ranges | Count mismatch tests |
| IN-04 | Zero/out-of-range literal or invalid terminator | Validate before indexing | Boundary tests |
| IN-05 | Duplicate/tautological source clause semantics unclear | Declare profile and compare reference checker | Reference-backed fixtures |
| IN-06 | Empty source clause already makes CNF UNSAT | Explicitly handle source-level contradiction | Empty-source-clause fixture |
| IN-07 | Duplicate source clauses and deletion multiplicity mishandled | Preserve database multiset semantics | Duplicate occurrence test |
| IN-08 | CRLF/LF/tabs/comments/final newline change parse | Byte-format corpus | Cross-platform fixtures |
| IN-09 | Hash computed after normalization | Hash original byte slice | Whitespace/comment mutation test |
| IN-10 | Digest encoding or algorithm ambiguous | Pin SHA-256 lowercase hex | Known-answer test |
| IN-11 | Source/proof paths swapped or stale artifacts replayed | Bind both identities in manifest | CLI provenance test |
| IN-12 | Oversized source exhausts memory | Explicit input limits | Large-input resource test |

### B. DRAT parser and format (DP)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| DP-01 | Clause spans lines or multiple clauses share a line | Parse grammar as whitespace-delimited token stream | Multiline/same-line fixtures |
| DP-02 | Comment syntax misclassified | Match documented comment grammar | Comment edge cases |
| DP-03 | Malformed deletion prefix | Parse operation token explicitly | Prefix mutation tests |
| DP-04 | Missing zero terminator or truncated proof | Detect incomplete clause at EOF | Truncation tests |
| DP-05 | Tokens follow terminator within a clause | Reject according to declared grammar | Trailing-token tests |
| DP-06 | Literal integer parse overflows | Checked parse and range validation | i64 boundary tests |
| DP-07 | Negation overflows at minimum signed integer | Avoid unchecked negation | MIN/MAX tests |
| DP-08 | Duplicate proof literal | Apply documented profile; never silently normalize | Reference comparison |
| DP-09 | Tautological proof clause | Apply documented profile consistently | Reference comparison |
| DP-10 | Empty-clause syntax mishandled | Recognize single zero terminator | Empty-clause test |
| DP-11 | Binary/compressed proof passed to text parser | Detect unsupported encoding | Explicit rejection test |
| DP-12 | Unicode whitespace or unexpected bytes alter tokenization | Define accepted byte whitespace | Byte-level tests |
| DP-13 | Step counter overflows | Checked counters | Synthetic limit test |
| DP-14 | Post-empty records processed inconsistently | Follow pinned reference profile | Trailing-record fixture |

### C. RUP checking (RP)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| RP-01 | Candidate negation assumptions incomplete | Negate every candidate literal exactly once | Unit tests and oracle |
| RP-02 | Contradictory assumptions missed | Detect opposite assignments | Focused test |
| RP-03 | Unit propagation misses forced assignment | Fixed-point propagation | Exhaustive bounded oracle |
| RP-04 | Empty unsatisfied clause not detected | Detect conflict at zero unassigned literals | Empty-clause fixture |
| RP-05 | Satisfied clause incorrectly propagates | Track satisfaction correctly | Satisfied-clause test |
| RP-06 | Tautology causes false conflict | Consistent profile semantics | Tautology fixture |
| RP-07 | Propagation order changes verdict | Permutation property test | Property-test report |
| RP-08 | Propagation fails to terminate | Monotonic assignment invariant and budget | Termination test |
| RP-09 | Variable index outside assignment vector | Validate before indexing | Fuzz/boundary tests |
| RP-10 | False-positive RUP acceptance | Independent oracle/reference comparison | Differential corpus |
| RP-11 | False-negative RUP rejection | Semantic canonical comparison | Reference corpus |
| RP-12 | Large formulas exhaust resources | Limits and safe stop | Stress/limit logs |

### D. RAT checking (RT)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| RT-01 | Wrong pivot selected | First literal pivot under declared convention | Pivot fixtures |
| RT-02 | Opposite-pivot active clause omitted | Enumerate every active clause containing negated pivot | Coverage test |
| RT-03 | Tautological resolvent misclassified | Complementary-literal detection | Resolution edge tests |
| RT-04 | Duplicate resolvent literals distort RUP | Canonicalize only when semantics permit | Reference fixtures |
| RT-05 | Non-RUP resolvent incorrectly passes | Reject candidate | Invalid RAT test |
| RT-06 | No opposite-pivot clauses; vacuity mishandled | Explicit universal-condition test | Vacuity test |
| RT-07 | Database mutates during RAT scan | Stable snapshot/iteration invariant | State test |
| RT-08 | Pivot/resolvent arithmetic overflows | Checked literal operations | Boundary tests |
| RT-09 | RAT bypassed after RUP fails | Exercise both paths | Branch coverage |
| RT-10 | Verdict differs from trusted checker | Quarantine and minimize counterexample | Differential report |

### E. Clause database and proof state (ST)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| ST-01 | Deletion depends on literal order | Set identity with database multiplicity preserved | Permutation test |
| ST-02 | Absent deletion has wrong behavior | Match pinned reference profile | Absent-deletion fixture |
| ST-03 | Duplicate clauses deleted with wrong multiplicity | Remove exactly one active occurrence | Duplicate deletion test |
| ST-04 | Unit deletion differs across checkers | Document profile and compare | Cross-check fixture |
| ST-05 | Deleted clause remains active for RAT | Remove from active database | State-transition test |
| ST-06 | New clause not active for later steps | Append after successful validation | Sequential dependency test |
| ST-07 | Failed addition partially mutates state | Validate then commit atomically | Atomicity test |
| ST-08 | Empty clause not terminal | Explicit terminal state | Final-empty tests |
| ST-09 | Post-empty records handled inconsistently | Stop at terminal point per profile | Trailing-record test |
| ST-10 | Counters overflow or misreport operations | Checked counters and definitions | Report consistency test |

### F. Mathematical correctness (ML)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| ML-01 | RUP preservation argument incorrect | Formalize propagation conflict implies entailment | Lean theorem |
| ML-02 | RAT preservation argument incorrect | Formalize pivot/resolvent preservation | Lean theorem |
| ML-03 | Deletion preservation lacks state qualification | Prove database weakening relation | Lean theorem |
| ML-04 | Empty clause accepted without sound derivation | Induct over proof steps | End-to-end theorem |
| ML-05 | DIMACS semantics differ from checker model | Parser/model correspondence | Refinement theorem |
| ML-06 | Clause set/multiset mismatch | Define clause identity and database multiplicity | Formal definitions/tests |
| ML-07 | Variable renaming/unused variables alter meaning | Prove invariance or define scope | Metamorphic test/theorem |
| ML-08 | Vacuous RAT condition mishandled | Formalize universal quantification | Theorem and test |
| ML-09 | Integer encoding differs from mathematical literals | Prove range/encoding invariant | Lean model |
| ML-10 | Executable accepts invalid proof | Differential fuzzing plus refinement | Independent/formal evidence |

### G. Rust implementation and API (RU)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| RU-01 | Malformed input panics | Remove unchecked user-input paths | Fuzz/no-panic tests |
| RU-02 | Allocation exhaustion/adversarial growth | Explicit limits and fallible allocation where practical | Resource tests |
| RU-03 | Report nondeterministic | Stable output contract | Repeated-run test |
| RU-04 | Success reported before terminal proof condition | Build report only after empty clause | API tests |
| RU-05 | CLI exits success on invalid/incomplete proof | Exit-code contract | CLI integration |
| RU-06 | JSON omits provenance | Versioned schema | Golden JSON |
| RU-07 | Error lacks context or leaks sensitive paths | Structured safe diagnostics | Error tests |
| RU-08 | Integer conversion truncates | Checked conversions | Boundary tests |
| RU-09 | Formatting/tests/Clippy regress | Exact-head CI | Green run at exact SHA |
| RU-10 | Public API breaks consumers | API/semver review | Downstream build |

### H. Independent and cross-language verification (CL)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| CL-01 | Second checker copies same algorithmic bug | Independently developed implementation | Provenance/code review |
| CL-02 | Rust verdict differs from drat-trim | Quarantine; preserve minimized case | Differential log |
| CL-03 | Rust verdict differs from rate | Investigate profile/unit deletion differences | Pinned rate report |
| CL-04 | C++ SAT-witness checker misrepresented as DRAT verifier | Keep capability/evidence classes separate | Capability matrix |
| CL-05 | Fixture corpus omits parser/RAT/deletion cases | Shared adversarial corpus | Coverage report |
| CL-06 | Cross-language boundary mutates bytes | Hash exact boundary bytes | Byte identity test |
| CL-07 | Reference version unpinned | Record source/binary versions and hashes | Reproduction manifest |
| CL-08 | Independent checker unavailable | Mark reproduction pending | Explicit status |
| CL-09 | Disagreement silently resolved | Block acceptance until diagnosed | Discrepancy record |

### I. Lean formal verification (LE)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| LE-01 | Formal clauses/CNF differ from Rust model | Define shared abstract semantics | Lean definitions |
| LE-02 | RUP soundness absent | Prove RUP addition preserves satisfiability | Kernel theorem |
| LE-03 | RAT soundness absent | Prove RAT addition preserves satisfiability | Kernel theorem |
| LE-04 | Deletion transition unproved | Prove deletion preserves satisfiability | Kernel theorem |
| LE-05 | Proof-sequence induction absent | Prove each accepted prefix preserves satisfiability | Inductive theorem |
| LE-06 | Parser refinement absent | Prove parsed bytes represent formal objects | Refinement theorem |
| LE-07 | Rust correspondence absent | Prove abstraction relation; fixtures alone insufficient | Explicit refinement |
| LE-08 | Hidden assumptions/axioms | Audit theorem assumptions | Axiom report |
| LE-09 | Toolchain/dependencies drift | Pin Lean toolchain | Reproducible build |
| LE-10 | Tests mistaken for theorem proof | Separate evidence classes | Assurance report |

### J. Security and adversarial robustness (SC)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| SC-01 | Oversized proof causes denial of service | Byte/step/time limits | Stress test |
| SC-02 | Pathological clauses trigger quadratic behavior | Profile and review data structures | Benchmark |
| SC-03 | Integer extremes trigger overflow | Checked arithmetic | Fuzz corpus |
| SC-04 | Malformed UTF-8/binary data crashes parser | Fail-closed parser | Mutation corpus |
| SC-05 | Repeated clauses inflate memory | Resource budget | Memory stress |
| SC-06 | TOCTOU changes checked input after hashing | Hash immutable bytes actually parsed | Integration test |
| SC-07 | Crafted proof causes nontermination | Monotonic propagation and budgets | Timeout test |
| SC-08 | Panic misreported as invalid proof | Distinguish internal error | Process test |
| SC-09 | Dependency/supply-chain drift | Lockfile, audit, pinned toolchain | Dependency evidence |
| SC-10 | CI secret exposed | Secret scanning/redaction | Workflow review |

### K. Performance and scalability (PF)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| PF-01 | Repeated database scans dominate runtime | Profile first | Benchmark baseline |
| PF-02 | Linear clause lookup dominates deletion | Indexed lookup preserving multiplicity | Before/after benchmark |
| PF-03 | Repeated allocations dominate propagation | Reuse buffers only after correctness | Allocation profile |
| PF-04 | RAT scans scale poorly | Pivot occurrence index with invalidation invariants | Benchmark and tests |
| PF-05 | Large proof exceeds memory | Streaming/bounded state | Peak-memory report |
| PF-06 | Optimization changes verdict | Differential regression corpus | Same-corpus report |
| PF-07 | Performance claim lacks reproducible setup | Pin hardware/input/toolchain | Benchmark manifest |

### L. CI, integration, release (CI)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| CI-01 | rustfmt blocks tests | Format gate and exact-head rerun | Green formatting job |
| CI-02 | Clippy fails after tests pass | Deny warnings | Green Clippy job |
| CI-03 | CLI path untested | Valid/invalid/incomplete integration tests | CLI logs |
| CI-04 | Lean bridge does not exercise DRAT semantics | DRAT-specific fixture interface | Bridge evidence |
| CI-05 | Workflow tests stale SHA/wrong branch | Assert and emit checkout SHA | Run metadata |
| CI-06 | Required job silently skipped | Required-check inventory | Branch protection audit |
| CI-07 | Toolchain/dependency drift | Pin versions and lockfile | Rebuild evidence |
| CI-08 | Release artifact differs from tested artifact | Hash build output | Artifact provenance |
| CI-09 | Retry erases original failure | Preserve first failure and rerun linkage | Continuity entry |

### M. Governance and scientific interpretation (RG)

| ID | Eventuality | Detection / containment | Closure evidence |
|---|---|---|---|
| RG-01 | Runtime acceptance described as formal proof | Label evidence class | Review checklist |
| RG-02 | Finite UNSAT instance overclaimed as P vs NP progress | State exact finite theorem/scope | Claim review |
| RG-03 | Solver status mistaken for certificate verification | Require proof bytes and checker result | CLI/API contract |
| RG-04 | Checker mistaken for solver | Separate generator/verifier roles | Architecture doc |
| RG-05 | Independent reproduction claimed without second codebase | Require independent provenance | Reproduction record |
| RG-06 | Lean proof claimed while obligations open | Formal status gate | Lean theorem/build evidence |
| RG-07 | Evidence not tied to immutable artifacts | Hash inputs, proof, checker, logs | Manifest |
| RG-08 | Failed experiments disappear | Preserve failures and counterexamples | Continuity register |
| RG-09 | Review self-certified | Independent reviewer and scope | Review record |
| RG-10 | Matrix stale after code changes | Re-evaluate impacted IDs per commit | Change-impact record |

## 5. Acceptance gates

| Gate | Required condition | Evidence |
|---|---|---|
| G0 Contract | DIMACS/DRAT profile, encodings, limits, terminal semantics frozen | DRAT_SPECIFICATION_PROFILE.md |
| G1 Parser | Valid/invalid grammar corpus and boundary tests pass | Parser test report |
| G2 Checker | RUP/RAT/deletion focused and bounded oracle tests pass | Rust test report |
| G3 CLI/API | Valid, invalid, incomplete, hash mismatch, resource paths tested | Integration logs |
| G4 Independent | Pinned independent checker agrees on corpus and target proof | Reproduction manifest |
| G5 Formal | Lean soundness/refinement proved or explicitly pending | Lean build/theorem evidence |
| G6 Adversarial | Fuzz, mutation, resource, failure-injection evidence | Corpus and logs |
| G7 Governance | Claims, scope, hashes, limitations, reviewer disposition recorded | Assurance record |
| G8 CI | Exact-head format, tests, Clippy, integration workflows pass | Run at exact SHA |

## 6. Baseline and known gap

At inspected head 1b698ff2c265cf88c05cd69e3dc0d4f6e3948622, PR #978 contains a Rust DRAT implementation, focused tests, a bounded two-variable truth-table oracle, source hashing, and a continuity entry. This matrix does not establish exact-head green CI, independent checker agreement, full format conformance, fuzz/resource coverage, or Lean soundness.

**Specific conformance risk:** the current implementation parses each physical line as a complete proof clause. The DRAT-trim grammar describes whitespace-delimited clause streams, so multiline clauses and multiple clauses on one line must be tested and the parser corrected before broad compatibility is claimed.

## 7. References

- DRAT-trim format and reference checker: https://github.com/marijnheule/drat-trim
- Independent Rust checker: https://github.com/krobelus/rate (documented profile differences include unit-clause deletion behavior)
- Supplementary format notes: https://github.com/curtisbright/drat-trim-t

References inform the profile; they do not replace pinned binaries, differential execution, or formal proof.


## N. Module 13 — durable E001–E020 lifecycle integration (bounded slice)

The following integration obligations describe the new TECT/event-store adapter. They are not canonical E001–E020 event IDs and must not be counted as universal registry coverage.

| Slice ID | Eventuality / failure | Implemented control | Required evidence | Status |
|---|---|---|---|---|
| M13-01 | TECT proposal exists only in volatile controller memory | Append proposal to ResearchEventStore | Exact-head persistence/reopen test | PASS |
| M13-02 | Transition is not durable or replay diverges | Rebuild Controller projection from verified event history | Replay equivalence and restart test | PASS |
| M13-03 | Supported/reproduced transition has no review request | Require unique prior review-request event for same claim | Negative and positive transition tests | PASS |
| M13-04 | Evidence ID is missing or not linked to claim | Resolve EvidenceRecord and check ProofRegistry claim linkage | Missing/unlinked evidence tests | PASS |
| M13-05 | Evidence mapping changes between review and decision | Pin and compare record digests during decision and replay | Tamper/registry-drift tests | PASS |
| M13-06 | Invalid lifecycle transition is persisted | Preflight with Controller before append; replay revalidates | Invalid transition and malformed-history tests | PASS |
| M13-07 | Event append succeeds but process exits before in-memory update or another writer advances the session | Treat event store as authority; rebuild projection; bind preflight to one sequence/hash snapshot | Crash/reopen and interleaving-writer tests | PASS |
| M13-08 | Caller claims identity/authorization without proof | Host ApprovalRegistry callback and HMAC one-time approver authorization; requester remains caller-labelled | Negative host-authorizer, self-approval, role-separation and identity-provider tests | BLOCKED |
| M13-09 | Registry and event store diverge across process restart | Pin/revalidate CampaignEvidenceRegistry digest; reject drift; retain signed approval snapshots in event journal | Restart, registry drift, and cross-store reconciliation tests | BLOCKED |
| M13-10 | Hash integrity mistaken for authenticity or scientific truth | Explicit non-promotion and non-truth markers | Governance review | PASS |
| M13-11 | Approval consumed or process interrupted between authorization and transition append | Persist signed authorization intent before consume; persist recovery snapshots; resume only ISSUED approvals; block terminal approvals | Pre-consumption and post-consumption fault injection, snapshot restore, no-reuse test | PASS |
| M13-12 | TECT proposal or transition lacks exact source commit provenance | Require lowercase 40-character commit SHA before any durable proposal/transition | Missing/malformed SHA rejection and event-log preservation test | PASS |
| M13-13 | Transition or authorization-failure record is orphaned, duplicated, or mismatched with its prior intent | Require exactly one prior matching intent; verify request digest, signed snapshot, terminal record, and replay disposition | Forged transition, orphan failure, duplicate intent, and snapshot-tamper tests | PASS |
| M13-14 | Candidate review is detached from the exact input assessment or occurrence mapping | Bind approval/transition to assessment event digest, input SHA-256, and selected candidate occurrence IDs; revalidate on replay | Assessment/input/candidate substitution regression tests | PASS |
| M13-15 | Independent reproduction is recorded against a different or unspecified input | Require campaign configuration and independent reproduction artifact to carry the same exact input SHA-256 | Campaign registry mismatch and TECT missing/mismatched reproduction input tests | PASS |

**Acceptance rule:** implementation and authored tests are not PASS evidence. Keep Module 13 IN PROGRESS until exact-head tests, static checks, failure-injection, and independent reproduction are recorded. Do not change canonical E001–E020 registry coverage rows from UNMAPPED/NOT_IMPLEMENTED based on these slice-level controls.


**M13 recovery boundary:** Authorization-intent and approval-recovery records are scoped Module 13 audit events, not canonical E001–E160 mappings. The last durable ISSUED snapshot may be resumed only after exact request and registry revalidation. A durable CONSUMED/REVOKED/EXPIRED snapshot without a committed transition is BLOCKED for manual review; the same approval is never reused.


### Module 13 focused verification snapshot

- Focused workflow `52443880180` at exact source commit `7f04931f1f2dd2efcfba7514b942a8bc4e5fa729` completed SUCCESS: lifecycle/persistence regression tests, scoped event-catalog validation (6 local event types), and Ruff all passed.
- Event-row disposition: 12 PASS; 3 BLOCKED (M13-08 requester identity/role policy, M13-09 cross-store transactional consistency, M13-13 explicit orphan/duplicate intent failure-injection coverage).
- The local catalog maps 6/6 Module 13 event types to stable M13 scope IDs. These remain `UNCLASSIFIED` against canonical E001–E160 until taxonomy review; canonical classification is 0/6.
- Six-dimensional coverage numerators are NOT MEASURED: the repository does not yet provide a verified per-event-to-dimension mapping for all 15 rows. No aggregate `C_Ω` is reported; documentation and test success are not substituted for missing dimension-specific evidence.

- Follow-on exact-head workflow `52444424740` at `7b50bc0ac151c69071fb43dd3e6f1a08679c0f27` passed the expanded orphan-failure and duplicate-intent adversarial tests, catalog validation, and Ruff.
