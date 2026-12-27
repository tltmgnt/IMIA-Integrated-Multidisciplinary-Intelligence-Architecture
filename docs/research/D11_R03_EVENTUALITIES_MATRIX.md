# D11-R03 ResearchOS eventualities matrix

**Artifact:** IMIA-PVNP-D11-R03-MATRIX-001  
**Purpose:** Prevent one-failure-at-a-time patching by enumerating the relevant input, semantic, representation, complexity, and assurance cases for the explicit DNF compiler.  
**Status:** Matrix defined; per-row closure requires exact-head Lean, test, and independent-reference evidence.  
**Claim state:** IN_PROGRESS  
**Scope guard:** This matrix concerns the compiler from an explicitly supplied finite list of signed-literal terms to formula-tree syntax. It does not silently assume a truth-table enumerator, circuit DAG, machine simulation, or P-vs-NP conclusion.

## 1. ResearchOS control protocol

Every matrix row follows the same evidence lifecycle:

1. **GENERATED** — state the case and its expected behavior.
2. **REPRESENTED** — identify the exact Lean definition, theorem, executable test, or independent oracle that represents it.
3. **VALIDATED** — run the pinned Lean build and the relevant executable checks.
4. **PRE-ADVERSARIAL SANDBOX** — run declared baseline checks in an isolated, deterministic environment before adversarial exposure. Record exact commit, toolchain, inputs, outputs, resource limits, exit status, and artifact hashes. Deny network access and secrets by default. A sandbox failure returns to repair; it is not an adversarial pass or failure.
5. **ATTACKED** — only after sandbox PASS, probe counterexamples, boundaries, malformed inputs, mutations, and alternative encodings.
6. **REPRODUCED** — repeat from the exact commit in a clean workflow or independent implementation.
7. **GOVERNED** — classify evidence as proved, sandbox-passed, adversarially tested, independently reproduced, conditional, blocked, or open.
8. **STABILIZED** — preserve exact source revision, logs, assumptions, sandbox manifest, attack corpus, and artifacts.

A row is not marked closed merely because a related broad theorem exists. The evidence must match the row's stated claim. A Lean theorem proves its quantified proposition; a finite test is evidence only for the tested finite cases.

## 2. Eventualities matrix

| ID | Dimension / eventuality | Expected semantic behavior | Required evidence | Current disposition |
|---|---|---|---|---|
| E01 | Empty DNF (zero terms) | False for every assignment; OR identity | Derive from `orAll [] = false`; Lean simp theorem and executable edge test | Follows from definition and general semantic theorem; dedicated named regression pending |
| E02 | DNF with one term | Result equals that term | General compiler correctness theorem; one-term regression | Covered parametrically by theorem; named regression pending |
| E03 | Multiple terms | True iff at least one supplied term is true | General compiler correctness theorem | Covered parametrically by theorem |
| E04 | Empty term (zero literals) | True for every assignment; AND identity | Derive from `andAll [] = true`; Lean simp theorem and executable edge test | Follows from definition and general semantic theorem; dedicated named regression pending |
| E05 | One-literal term | Result equals positive or negative literal | `eval_literalCircuit`, minterm theorem, positive/negative regression | Literal theorem covers both polarities; named regression pending |
| E06 | Multi-literal term | True iff every listed literal is satisfied | `eval_mintermCircuit` for arbitrary finite lists | Covered parametrically by theorem, subject to exact-head build |
| E07 | Positive literal | Reads the selected input bit | `eval_literalCircuit` positive branch | Proved in source; exact-head build pending |
| E08 | Negative literal | Negates the selected input bit | `eval_literalCircuit` negative branch | Proved in source; exact-head build pending |
| E09 | Repeated literal | Repetition preserves conjunction/disjunction semantics | General theorem plus duplicate-preservation regression | Semantics follows from list folds; canonicalization is not implemented |
| E10 | Contradictory term (x and not-x) | Always false | Lean contradiction lemma or exhaustive finite regression | Not yet separately asserted |
| E11 | Repeated terms | Repetition preserves DNF truth value | General theorem plus duplicate-term regression | Semantics follows from list folds; canonicalization is not implemented |
| E12 | Variable ordering | Reordering literals/terms preserves Boolean meaning | Permutation-invariance lemmas or independent exhaustive test | Not separately formalized; compiler preserves supplied order |
| E13 | Variable width zero | Only empty terms and empty DNF are representable; identities remain consistent | Lean boundary theorem at m=0 | Not separately asserted |
| E14 | Unused variables | Output does not depend on unused assignment coordinates | Input-support theorem or finite differential test | Not separately asserted |
| E15 | Assignment extremes | All-false, all-true, and mixed assignments behave correctly | Parametric theorem; exhaustive assignments for small m | Universal assignment parameter in theorem; finite exhaustive regression pending |
| E16 | Every assignment at finite width | Compiler and list semantics agree for all assignments | Enumerate all 2^m assignments for selected small m; compare independent evaluator | Not yet retained as a dedicated exhaustive test artifact |
| E17 | Invalid variable index | Cannot be represented by `Fin m` | Type-level boundary and compile test | Prevented by type representation; document as a type-safety invariant |
| E18 | Formula-tree structure | Output contains only input, constants, NOT, AND, OR constructors | Structural theorem / syntax inspection | Compiler construction is explicit; separate structural theorem pending |
| E19 | Formula size and depth | Count every repeated subtree; establish explicit upper bound | Recursive size/depth definitions and Lean bounds | Open; current file has no compiler size theorem |
| E20 | DAG sharing alternative | Shared subexpressions may reduce size, but require a distinct graph representation and semantics | Separate DAG type, evaluator, and correctness proof | Out of current formula-tree scope |
| E21 | Full truth-table conversion | Enumerate satisfying assignments and construct the DNF list | Define conversion from `TruthTableDNF`; prove list and circuit semantics | Open; current compiler accepts an explicit list only |
| E22 | Input-width growth | General truth-table DNF may be exponential in m | Exact term/literal upper bounds and examples | Mathematical limitation documented; no polynomial-in-m bound claimed |
| E23 | Fixed local transition width | If m is fixed by machine M, truth-table DNF size is a machine-dependent constant | Freeze local input width and prove bound | Conditional route identified; transition instantiation open |
| E24 | One-step machine correspondence | Local formulas implement the actual transition relation | Configuration encoding and local update correspondence theorem | Open |
| E25 | Repeated-step unrolling | Layered circuit simulates T machine steps | Induction over time layers | Open |
| E26 | Uniform generation | Circuit description is effectively generated from M, n, and a computable T(n) | Executable generator plus encoding/time proof | Open |
| E27 | Toolchain reproducibility | Pinned Lean toolchain compiles all imported modules from exact commit | Exact-head CI, logs, toolchain and dependency lock evidence | Current revision's workflows pending |
| E28 | Independent reproduction | Separate evaluator/reference agrees without importing compiler implementation | Independent Rust/Python/Sage reference and retained output | Open for this compiler increment |
| E29 | Adversarial falsification | Boundary and counterexample search finds no mismatch in declared finite test domain | Small-width exhaustive enumeration and mutation tests | Open |
| E30 | Claim governance | No bounded or representation-level result is promoted to a general complexity theorem | Scope audit and artifact consistency check | Scope limitation explicitly retained |
| E31 | Pre-adversarial sandbox | Candidate completes declared baseline checks in isolation before adversarial exposure | Isolated runner; pinned toolchain; deterministic fixtures; no ambient credentials; network denied by default; CPU/memory/time bounds; exact commit and artifact hashes; explicit pass/fail manifest | Mandatory gate specified; runner and CI integration pending |
| E31 | Pre-adversarial sandbox | Candidate completes declared baseline checks in isolation before adversarial exposure | Isolated runner; pinned toolchain; deterministic fixture set; no ambient credentials; network denied by default; CPU/memory/time bounds; exact commit and artifact hashes; explicit pass/fail manifest | New mandatory gate; implementation and CI wiring pending |

## 3. Pre-adversarial sandbox contract

The sandbox is a mandatory transition gate between baseline validation and adversarial testing; it is not a substitute for either. It must:

- check out and identify the exact immutable commit under test;
- use the repository-pinned Lean toolchain and locked dependencies;
- run the declared baseline compiler build and deterministic regression suite;
- execute without inherited secrets or credentials and with network access disabled by default;
- apply explicit time, memory, and process limits;
- preserve command lines, environment/toolchain identifiers, test inputs, exit codes, logs, and artifact hashes in a machine-readable manifest;
- distinguish `PASS`, `FAIL`, and `INCONCLUSIVE` (including infrastructure failure);
- allow transition to `ATTACKED` only on `PASS`; `FAIL` returns to repair, and `INCONCLUSIVE` requires rerun or investigation.

A sandbox pass establishes only that the declared baseline completed in that controlled environment. It does not establish correctness beyond the formal theorem and tests actually run, nor does it imply adversarial resistance. CI wiring and a separately auditable sandbox manifest remain open until implemented and exercised on an exact PR head.

## 4. Universal versus exhaustive coverage

The theorem `eval_compileDNF` is quantified over every assignment and every explicit finite term list at width m. If it compiles successfully, it establishes semantic preservation for those inputs parametrically; it is stronger than testing a handful of assignments.

That theorem does **not** automatically establish the separately listed properties of canonicalization, permutation invariance, formula-size bounds, truth-table enumeration, or machine simulation. Those require their own statements and evidence.

For finite regression, exhaustively enumerate all assignments for small widths (at minimum m = 0, 1, 2, 3) over a deliberately selected family of term lists containing empty lists, repeated literals, contradictory literals, duplicate terms, and reordered terms. Record the number of cases, deterministic seed if randomized generation is added, and exact commit SHA. Finite exhaustive checks are falsification evidence, not replacements for the universal Lean theorem.

## 5. Alternative solution paths

Keep multiple mathematically distinct routes alive rather than forcing every obligation through the explicit DNF representation:

- **Route A — Explicit DNF formula tree:** current implementation; simple semantic proof, but formula-tree duplication can increase size.
- **Route B — Truth-table-derived DNF:** connect the existing truth-table semantics to an actual satisfying-assignment enumerator, then compose with Route A. This closes the representation gap but remains exponential in variable width in general.
- **Route C — Direct local Boolean circuit synthesis:** construct gates directly from the fixed transition table, avoiding a generic truth-table compiler and proving a machine-dependent gate bound.
- **Route D — Shared DAG representation:** use explicit node identities and fan-out to share subexpressions; separately define graph semantics and gate counting.
- **Route E — Alternative normal forms / factorizations:** explore CNF, algebraic normal form, decision diagrams, or structured formulas where useful; compare semantic correctness and size rather than assuming one representation dominates.

No route may inherit another route's proof obligations without an explicit refinement or equivalence theorem.

## 6. Acceptance gates

- [ ] Pinned Lean compilation succeeds for the exact PR head.
- [ ] Pre-adversarial sandbox returns PASS with an immutable manifest for the exact PR head.
- [ ] Sandbox failure and inconclusive states demonstrably block adversarial-stage promotion.
- [ ] All eight required workflows succeed on that exact head.
- [ ] Empty DNF and empty term identities have explicit regression coverage.
- [ ] Positive and negative literal cases are explicitly exercised.
- [ ] Repeated and contradictory literals/terms are covered by finite exhaustive tests.
- [ ] All assignments are enumerated for selected small widths and compared with an independent evaluator.
- [ ] Formula-tree size/depth claims are either proved or explicitly left unclaimed.
- [ ] Truth-table-to-DNF conversion is separately formalized before claiming it is implemented.
- [ ] Independent reproduction artifact is retained and tied to the same commit.
- [ ] D11-R03 claim remains IN_PROGRESS until machine configuration, one-step, unrolling, and uniformity obligations are closed.

## 7. Evidence ledger

For every run, retain:
- PR number and exact head SHA;
- workflow and job identifiers;
- toolchain and dependency versions;
- commands executed and exit status;
- relevant logs and generated artifacts;
- matrix row IDs covered;
- failed rows, counterexamples, and unresolved assumptions;
- whether evidence is formal proof, executable test, independent reproduction, or conditional derivation.

**Current decision:** The matrix is a coverage plan, not a proof certificate. The pre-adversarial sandbox is a mandatory specified gate; its runner/CI integration is not yet implemented and must not be represented as passing. The pre-adversarial sandbox is specified as a mandatory gate; its runner/CI integration is not yet implemented and must not be represented as passing. The current compiler theorem addresses explicit-list semantic preservation only. The complete D11-R03 machine-to-circuit claim remains **IN_PROGRESS**.
