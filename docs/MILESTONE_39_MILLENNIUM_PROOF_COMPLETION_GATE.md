# Milestone 39 — Millennium Problem Proof Completion Gate Ω

## Purpose

Prevent bounded computational experiments, surrogate models, or internal test
suite success from being mislabeled as a solution to a Millennium Prize Problem.
This milestone formalizes the distinction between computational validation and
a complete mathematical proof.

## Six campaign baselines

The six prior campaign tracks are preserved as
`BOUNDED_COMPUTATIONAL_BASELINE` and `NOT_VERIFIED`:

| Problem | Reported experiment | Why it is insufficient |
|---|---|---|
| Riemann Hypothesis | Numerical partial sum with 25,000 terms, two implementations | Finite numerical agreement cannot establish a universal statement about all nontrivial zeros. |
| P vs NP | All 16 assignments of one small SAT instance | One bounded instance cannot prove a uniform complexity-class result. |
| Navier–Stokes | Surrogate heat-equation calculation | A heat equation is not the 3D incompressible Navier–Stokes problem. |
| Yang–Mills | Compact U(1) toy model | U(1) is not the required non-Abelian theory or continuum mass-gap construction. |
| BSD | Finite-field point counts | Counts do not prove analytic/algebraic rank equality or the full leading-term formula. |
| Hodge | Synthetic matrix-rank calculations | Matrix rank does not establish algebraicity of every qualifying rational Hodge class. |

The baseline registry also records outstanding external reproduction and missing
campaign preregistration. These values are descriptive of the reported cycle,
not an assertion that no additional work exists elsewhere.

## Seven mandatory gates

1. **Exact problem formalization:** exact statement, source, explicit quantifiers
   and assumptions, and expert statement-fidelity review.
2. **Research gap identification:** review of known results, explicit unproved
   gap, dependency map, and declared literature-review completion.
3. **Novel theorem or counterexample:** a theorem or qualifying counterexample
   artifact with a novelty-review reference.
4. **Complete proof derivation:** proof artifact and digest, dependency manifest,
   all lemmas and assumptions, and complete-argument review.
5. **Formal verification:** proof-assistant run, exact statement/proof digest
   binding, passing result, axiom audit, no unacknowledged axioms, and statement
   correspondence review.
6. **Independent reproduction:** separate runner and environment, matching proof
   digest, reproduction report, and reproduced outcome.
7. **Independent expert review:** independent reviewer, dated report, rationale,
   conflict disclosure, and explicit approval.

Any missing or mismatched item blocks completion. The result is
`NOT_VERIFIED`, never a partial `SOLVED`.

## API

```python
from imia.millennium_proof_gate import campaign_baseline, evaluate_proof_completion

baseline = campaign_baseline("p-vs-np")
assessment = evaluate_proof_completion(
    problem_id="p-vs-np",
    exact_statement=...,
    research_gap=...,
    mathematical_contribution=...,
    proof=...,
    formal_verification=...,
    independent_reproduction=...,
    expert_review=...,
)
```

All records are evidence declarations supplied by callers. The module does not
run a proof assistant, authenticate signers, verify an external report, or
independently judge the mathematics. A `SOLVED` result means all declared gates
are present and internally consistent; it is a candidate proof-completion
record, not Clay Mathematics Institute prize acceptance. External trusted
verification and human mathematical judgment remain mandatory.

## Governance boundary

- Existing campaign results are not erased or retroactively promoted.
- Computational test-suite success is not proof completion.
- No automatic TECT-X promotion or ProofRegistry mutation occurs.
- A formal checker verifies the encoded theorem, not automatically its fidelity
  to the original Clay statement; the correspondence review is a separate gate.
- SHA-256 digest binding detects changed content but does not authenticate a
  signer or establish truth.
- Independent runner/environment labels are declarations; deployments must
  enforce isolation and authenticate attestations.

## Tests authored

Eleven focused tests cover baseline scope, all six tracks, missing proof evidence,
complete gate evaluation, axiom policy, statement digest binding, independent
reproduction, expert review, counterexample contribution type, unknown problems,
and deterministic assessment digests. Test execution is not implied by authorship.
