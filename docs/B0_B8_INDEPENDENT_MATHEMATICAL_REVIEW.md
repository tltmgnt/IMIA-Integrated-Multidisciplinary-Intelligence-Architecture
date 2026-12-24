# B0–B8 Independent Mathematical Review Package

## Purpose and review status

This package defines the scope and questions for an independent mathematical review of the bounded Jordan-quiver benchmark series B0–B8. It is a reviewer aid, not a review, endorsement, proof certificate, or claim of mathematical acceptance.

**Status:** review requested by maintainers; no independent mathematical review is represented by this document. Reviewers should work from the cited source revision and report findings independently.

## 1. Mathematical setup

Let (V) and (W) be finite-dimensional vector spaces over a field (k). A Jordan-quiver framed datum consists of
- (X,Y\in\operatorname{End}(V)),
- (I\in\operatorname{Hom}(W,V)),
- (J\in\operatorname{Hom}(V,W)).

The moment-map expression used by this benchmark is
[
\mu(X,Y,I,J)=[X,Y]+IJ=XY-YX+IJ\in\operatorname{End}(V).
]
The zero-fiber condition is (\mu=0).

The positive stability condition used here is that the smallest subspace of (V) containing \(\operatorname{Im}(I)\) and invariant under both (X) and (Y) is all of (V). Equivalently, the span of all vectors obtained by applying finite words in (X,Y) to vectors in \(\operatorname{Im}(I)\) equals (V). In finite dimension this closure can be computed by iterative span expansion until rank stabilizes; a fixed word-length cutoff is not a valid substitute in general.

For (G\in GL(V)), the change of basis action is
[
(X,Y,I,J)\mapsto(GXG^{-1},GYG^{-1},GI,JG^{-1}).
]
A reviewer should independently verify the convention, dimensions, and covariance identity
[
\mu(G\cdot(X,Y,I,J))=G\mu(X,Y,I,J)G^{-1}.
]
Consequently, the zero-moment-map predicate and the generated-subspace dimension are invariant under this action.

## 2. Benchmark progression and evidence scope

| Benchmark | Finite computational scope | Explicit non-claim |
|---|---|---|
| B0–B1 | Small framed Jordan-quiver examples; exact rational moment-map/stability checks; finite chart and overlap calculations for the stated examples | No global geometric isomorphism follows from a finite chart calculation |
| B2 | (\dim V=2,\dim W=1); exact rational matrix moment map, stability, gauge action and evidence digest | No global quotient construction or general smoothness theorem |
| B3 | (\dim V=2,\dim W=2); exact rational data, column-generated stability and gauge covariance tests | No theorem beyond the tested finite cases |
| B4 | (\dim V=3,\dim W=1); iterative invariant-subspace closure and exact gauge tests | No general quotient or classification result |
| B5 | (\dim V=3,\dim W=2); exact rational checks and adversarial fixtures | No general geometric theorem |
| B6 | Metamorphic checks for composition, inverse, on-shell invariance and off-shell covariance across B2–B5 | Not an independent mathematical oracle; it exercises benchmark implementations |
| B7 | Standalone exact-rational reference calculation of moment map, generated span and gauge transforms; comparisons against B2–B5 | Independence of calculation layer does not imply independent fixture generation, proof, or human review |
| B8 | 96 seeded rational cases; seeds 7, 41 and 20261224; dimensions (\dim V=2..4,\dim W=1..2); gauge covariance, generated-span rank/stability, replay and different-seed checks; trace-invariant obstruction example | Finite seeded tests do not establish exhaustive classification, quotient geometry, global identification, or a general theorem |

The B7 oracle is designed not to import B2–B6 production benchmark classes. B8 adds independently generated inputs rather than relying solely on shared benchmark fixtures. These are meaningful computational independence improvements, but they do not replace an independently authored proof or a second independent mathematical implementation.

## 3. Exactness and implementation questions

Please inspect the source at the reviewed commit, not only this summary.

1. Are all rational inputs parsed exactly, with floats and booleans rejected where appropriate?
2. Are matrix shape and dimension checks complete, including malformed, empty, ragged and incompatible inputs?
3. Does the moment-map implementation use the declared sign convention (XY-YX+IJ)?
4. Does the stability algorithm compute the full invariant closure and terminate for the stated finite-dimensional inputs?
5. Does the gauge transform implement all four components with the correct left/right action?
6. Is the covariance identity checked for both zero and nonzero moment maps?
7. Are singular gauges rejected, and are exact inverses computed without floating-point conversion?
8. Does the trace obstruction prove only what it claims? A differing trace for a conjugated endomorphism is an obstruction to conjugacy; it is not a complete criterion for non-conjugacy of framed quiver data under the full group action.
9. Are B8 fixtures reproducible from the declared seeds and generator version? Are the seed, dimensions, generated values, and replay digest retained sufficiently to reproduce a failure?
10. Are the test oracle and fixture generator sufficiently independent from the production code to make the comparison informative? Identify any shared algorithms, conventions, helper code, or assumptions.
11. Do tests include stable and unstable cases, zero and nonzero moment maps, rational denominators, rank-deficient framing, and adversarial invalid inputs?
12. Are any test assertions tautological because expected values are derived through the same operation under test?

## 4. Geometry and theorem-boundary questions

The software suite primarily checks finite-dimensional algebraic identities and predicates on rational matrices. It does not, by itself, construct the affine or GIT quotient, prove the quotient has the asserted scheme/variety structure, establish smoothness, or prove a global identification with a known Nakajima quiver variety.

An independent reviewer should separately assess:

- Which base field and characteristic assumptions are required for each algebraic statement?
- Which stability convention is used, and how does it correspond to the chosen GIT character?
- What quotient is intended: set-theoretic orbit space, categorical quotient, or a specified GIT quotient?
- What is the exact theorem statement being claimed, with all hypotheses and conclusion?
- Which steps require algebraic geometry beyond finite matrix computation?
- Are chart maps defined on the correct open sets, and are overlap maps mutually inverse and compatible with the quotient construction?
- Are claims about smoothness, dimension, symplectic structure, or global isomorphism separately proved?

No answer to these questions should be inferred merely from successful Python tests, CI, Lean compilation, or finite seeded experiments.

## 5. Formal verification boundary

A successful Lean job establishes that the checked Lean project compiled under its pinned toolchain and dependencies. It does not establish that an informal mathematical claim was correctly formalized, that a theorem statement matches the intended geometric claim, or that omitted assumptions are valid. Reviewers should inspect the actual declarations, imported axioms, theorem statements, and correspondence between code and mathematics.

## 6. Reproduction protocol

At the reviewed commit:

1. Record the full commit SHA and toolchain/dependency lock state.
2. Create a clean environment and install the declared development dependencies.
3. Run the B0–B8 targeted tests and full test suite.
4. Run Ruff checks, the B8 fixture generator/replay tests, and all relevant Lean checks.
5. Record exact commands, exit codes, generated artifact hashes, and any nondeterminism.
6. Independently reimplement at least the moment-map and stability calculations for a reviewer-selected subset of generated fixtures; do not import the project oracle or production benchmark classes for that cross-check.
7. Report counterexamples with minimized raw rational inputs and exact expected/actual outputs.

A green CI result is software evidence only. It is not the independent review outcome.

## 7. Required reviewer report

Please return:

- Reviewer identity and relevant expertise (as the reviewer chooses to disclose).
- Exact commit SHA and commands executed.
- Mathematical statement(s) reviewed, written explicitly.
- Assumptions and conventions checked.
- Independent derivations or independently implemented calculations.
- Findings classified as: **verified**, **verified with qualifications**, **not verified**, or **counterexample found**.
- Reproducible counterexamples, if any.
- Unresolved proof obligations and recommended corrections.
- A clear statement on whether the review covers computational implementation only or any theorem-level claim.

Do not describe a theorem as proved unless the reviewer supplies a valid proof of the exact stated theorem under explicit assumptions.

## 8. Acceptance gates

1. **Software gate:** relevant CI and reproducibility checks pass on the reviewed commit.
2. **Independent computation gate:** reviewer independently reproduces selected calculations without importing the project implementation.
3. **Mathematical review gate:** reviewer evaluates exact statements, assumptions, and proof obligations.
4. **Theorem gate:** any theorem claim is supported by a complete proof or an appropriately scoped formalization whose statement fidelity and assumptions have been reviewed.

Passing one gate does not imply passing the next. Until the independent review and theorem-level obligations are completed, the overall mathematical assurance status remains **pending**.

## 9. Primary source locations

Review the repository implementation and tests at the exact commit under review, including:
- B2–B5 benchmark modules and their tests;
- B6 metamorphic tests;
- B7 standalone reference oracle and tests;
- B8 seeded fixture generator, tests, and assurance-boundary documentation;
- CI workflow definitions and Lean project declarations.

This document intentionally avoids asserting source paths for B8 files beyond those verified in the reviewed revision. The PR and commit history should be used to identify exact paths and revisions.
