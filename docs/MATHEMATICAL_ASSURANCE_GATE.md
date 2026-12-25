# IMIA Mathematical Assurance Gate (MAG) v1.0

## Purpose

MAG prevents a computational result, symbolic manipulation, empirical observation, conjecture, or theorem from being represented as a stronger kind of knowledge than its evidence supports. It is a claim-level contract, not a single universal proof method.

## Claim classes and acceptance standards

| Claim class | Minimum evidence for review eligibility | What it does not establish |
|---|---|---|
| `COMPUTATIONAL_OBSERVATION` | Frozen inputs/protocol, domain, assumptions, reproducible execution, tests, limitations, independent implementation or an explicit justified exception | A theorem or general result |
| `EMPIRICAL_RESULT` | Above plus estimand/design, uncertainty, controls, sensitivity, provenance, and independent reproduction plan/result | Causality beyond the design assumptions |
| `SYMBOLIC_IDENTITY` | Exact expression/domain, transformation derivation, singularity/domain checks, independent CAS or hand derivation, counterexample search | A theorem outside the declared domain |
| `FORMAL_THEOREM` | Precise proposition and hypotheses, proof artifact, kernel-checked proof status, pinned prover/toolchain | Truth of unstated hypotheses or correctness of external axioms |
| `CONJECTURE` | Precise statement/domain, supporting evidence, attempted counterexamples, explicit `CONJECTURE` disposition | Proof or acceptance as established knowledge |

A conjecture may be accepted as a well-formed research target while remaining explicitly unproved. No gate may silently convert a conjecture into a theorem.

## Required claim record

The JSON Schema at `schemas/mathematical_claim.schema.json` is normative. Every claim includes:
- stable ID, exact statement, claim class, domain, and explicit assumptions;
- derivation method and derivation artifact digest;
- individually identified proof obligations and their statuses;
- counterexample-search method, scope, and result;
- independent implementation/review status and artifact digest where required;
- software-test, mathematical-review, and (for theorem claims) formal-proof status;
- source/input provenance and known limitations.

Digests are integrity fingerprints, not signatures or proof of custody. A status of `NOT_PERFORMED` is not a pass.

## Fail-closed decision

`assess_mathematical_claim` returns blockers and `eligible_for_review`. It does not assert truth, certify a theorem, or mutate an epistemic state. Missing fields, unknown statuses, unresolved required obligations, absent provenance, and unsupported claim-class evidence block eligibility. The caller must preserve the full result and its input digest.

## Required independent checks

1. Derive the result from the stated definitions and hypotheses without copying the implementation.
2. Check dimensions/types/domains, boundary cases, singularities, degeneracies, and limiting behavior.
3. Search for counterexamples using a method appropriate to the claim (symbolic, exhaustive finite, randomized/property-based, numerical, or adversarial).
4. Compare a genuinely separate implementation or derivation; shared code paths do not count as independence.
5. For formal theorems, check the proof artifact with the declared trusted kernel and record prover/toolchain versions and axioms.
6. Preserve failed attempts and negative results; do not delete counterexamples that contradict a claim.

## Non-goals and limits

MAG cannot determine whether a reviewer is genuinely independent, authenticate external data merely from a hash, prove the soundness of arbitrary software, or replace expert judgment. Statistical evidence is not a mathematical proof. Formal proof is conditional on its hypotheses, axioms, and trusted kernel. A passing CI run validates only the tested software contract.

## Local validation

Run `pytest tests/test_mathematical_assurance.py` and `ruff check src/imia/mathematical_assurance.py tests/test_mathematical_assurance.py`.


## Producer integration: finite polynomial engine

`imia.polynomial.solve_polynomial_problem` and `search_polynomial_conjecture` now attach a `mathematical_assurance` object containing the claim dossier and the gate's assessment. The solver is classified as a bounded computational observation; the search remains a conjecture. A counterexample is recorded as a blocker. A no-counterexample result is explicitly limited to the enumerated finite domain.

The adapter deliberately marks independent verification and mathematical review as `NOT_PERFORMED`. The solver's second pass uses the same implementation and therefore is not an independent implementation. The adapter consequently returns `BLOCKED` pending a separate implementation/reviewer and required review evidence. This is intentional fail-closed behavior, not a test failure.
