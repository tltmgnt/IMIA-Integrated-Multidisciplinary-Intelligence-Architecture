# W27.35 — Six Mathematical Candidate Development and Evidence Binding

## Purpose

This work package converts the six scaffold candidate records into problem-specific, unrestricted mathematical development plans and establishes an evidence-binding contract. These files are research plans, not proofs, accepted candidates, or independent reproduction receipts.

## Campaign matrix

| Problem | Development plan | Authoritative evidence register | Primary mathematical bridge |
|---|---|---|---|
| Riemann Hypothesis | [Plan](development/riemann-hypothesis.json) | [Register](evidence/riemann-hypothesis.json) | Explicit formula / global positivity or operator theorem |
| P versus NP | [Plan](development/p-vs-np.json) | [Register](evidence/p-vs-np.json) | Uniform SAT algorithm or lower bound with correct model bridge |
| Navier–Stokes | [Plan](development/navier-stokes.json) | [Register](evidence/navier-stokes.json) | Critical-norm control or admissible singularity construction |
| Yang–Mills | [Plan](development/yang-mills-mass-gap.json) | [Register](evidence/yang-mills-mass-gap.json) | Continuum construction plus uniform positive spectral gap |
| Birch–Swinnerton-Dyer | [Plan](development/birch-swinnerton-dyer.json) | [Register](evidence/birch-swinnerton-dyer.json) | Both rank inequalities; separately the leading coefficient formula |
| Hodge | [Plan](development/hodge-conjecture.json) | [Register](evidence/hodge-conjecture.json) | Rational cycle-class surjectivity for all varieties/codimensions |

## Evidence-binding contract

Every submitted argument must bind:
1. Frozen official statement and source URL/version/digest.
2. Exact definitions, domains, quantifiers, assumptions, and normalization conventions.
3. A numbered derivation with each inference justified.
4. Lemma/theorem dependency graph and provenance for every imported result.
5. Counterexample attempts, failed approaches, and unresolved obligations.
6. Artifact paths and SHA-256 digests for manuscript, code, and formal proof artifacts.
7. A machine-readable relation to the existing campaign evidence register.

No digest is populated until the actual artifact exists and is hashed. No evidence register is to be populated with a planned, hypothetical, or unreviewed result.

## Formalization and reproduction

- Formalize precise intermediate lemmas and the final theorem only when the statement and imports are stable.
- Kernel checking is evidence about the formalized proposition; it does not establish that the proposition matches the official target unless statement fidelity is separately audited.
- Independent reproduction requires an independent mathematician to reconstruct the argument from the frozen statement and cited prerequisites. Replaying the author's code or Lean build is not independent mathematical reproduction.
- Record reviewer identity, affiliation, conflicts, method, scope, result, artifact digest, and signature only when supplied and externally verifiable.
- Keep statuses separate: DEVELOPMENT_PLAN_NOT_PROOF → SUBMITTED_ARGUMENT → FORMAL_CHECKED (if applicable) → INDEPENDENTLY_REPRODUCED → ACCEPTED. A failure or partial result must remain explicit.

## Unrestricted-scope policy

No bounded run, finite table, finite-height verification, finite-instance experiment, numerical simulation, or special-family result is accepted as proof of an unrestricted universal statement. Such work may be diagnostic and must be labelled accordingly. The six plans deliberately retain analytic, algebraic, structural, computational, probabilistic, and conditional routes where relevant.

## Acceptance criteria for W27.35

- Six development JSON files exist and parse.
- Each plan states the exact target, unrestricted scope, mathematical work program, proof obligations, falsifiers, deliverables, and evidence-binding fields.
- Each plan links to its existing workspace, candidate record, and evidence register by canonical repository path.
- No proof, independent reviewer, reproduction receipt, or solution is fabricated.
- CI validates repository structure only; mathematical correctness requires separate proof review.

## Current status

The six plans in this PR are development specifications. Their proof artifacts, argument digests, formalization artifacts, and independent reproduction receipts are intentionally empty. The next research step is to write and submit actual derivations against these plans.
