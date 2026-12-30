# Independent Discovery and Verification Network (IDVN)

## Purpose

IDVN coordinates independent implementations, external reproductions, formal proof review, scientific falsification, and evidence-based claim disposition. It composes with existing IMIA authorities; it does not create replacement review registries, reproduction stores, proof registries, or evidence journals.

## Existing components reused

- `independent_verifier.py`: injected reference implementation and bounded output comparison.
- `independent_reproduction.py`: signed reproduction packet eligibility and external trust-registry checks.
- `independent_verifier_receipt.py` and signed verification modules: cryptographic receipt verification.
- `formal_review.py`, `g6_acceptance_gate.py`, and Lean replay/axiom audit: proof execution and review boundaries.
- `independent_review_gateway.py` and cross-domain evidence review/reproduction: external review intake and evidence replay.
- TECT-X and existing claim/evidence registries remain the governance and persistence authorities.

## New network contract

`imia.independent_discovery_network` validates typed lane receipts and computes a deterministic evidence-bundle digest. Required lanes are explicit per claim; there is no universal fixed recipe that incorrectly treats every scientific or engineering claim as a theorem.

Supported lanes:

1. `independent_implementation` — separately identified implementation and method; matching results are bounded to the frozen inputs.
2. `external_reproduction` — reproducer-controlled execution, candidate artifact received before execution, distinct method, and conflict review.
3. `formal_proof_review` — proof review with statement-fidelity and assumption/axiom checks.
4. `scientific_falsification` — a scoped attempt to find counterexamples; a found counterexample rejects the claim, while no counterexample is only bounded negative-search evidence.

Every receipt binds claim identity, source and artifact digests, actor, organization, implementation, environment, method, scope, time, conflict review, and outcome. Identity and independence declarations still require external audit.

## Claim disposition

- `BLOCKED`: required evidence is missing, invalid, stale, or inconclusive.
- `REJECTED`: decisive counterevidence, failed reproduction, mismatching implementation, or rejected formal review.
- `ELIGIBLE_FOR_HUMAN_ACCEPTANCE`: all explicitly required evidence lanes pass, but no human decision is bound.
- `ACCEPTED`: a separate human ACCEPT decision is bound to the exact evidence-bundle digest and declares an authorized review basis.

The validator does not authenticate the human, institution, signatures, or actual execution. It does not automatically promote a claim. Acceptance is only as broad as the frozen statement, domain, assumptions, evidence, and review authority.

## Usage

```python
from imia.independent_discovery_network import assess_discovery_network

assessment = assess_discovery_network(
    frozen_claim,
    lane_receipts,
    required_lanes=[
        "independent_implementation",
        "external_reproduction",
        "formal_proof_review",
        "scientific_falsification",
    ],
)
```

Use claim-specific required lanes. For an empirical claim, formal proof review may be inapplicable; for a mathematical theorem, formal proof review and statement-fidelity review may be mandatory. Record inapplicable lanes with a reason in the campaign dossier rather than silently treating them as passed.

## Verification boundary

Unit tests validate schema, separation declarations, lane requirements, evidence-bundle binding, and counterexample rejection. They do not constitute an external reproduction, qualified proof review, scientific validation, or real-world identity verification. All receipts remain declarations until validated by the corresponding external trust and execution authorities.
