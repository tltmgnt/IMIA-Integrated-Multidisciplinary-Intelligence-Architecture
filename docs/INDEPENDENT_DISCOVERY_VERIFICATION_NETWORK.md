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


## IRRL-Ω review binding integration

The follow-on adapter `imia.idvn_irrl_integration` binds each IDVN lane receipt to a completed IRRL-Ω workflow:

1. The report digest must match the stored report payload and its assigned reviewer, dossier revision, and dossier digest.
2. An independent audit must exist, be bound to the exact report digest, and have outcome `COMPLETE`.
3. A separate governance actor must record `ACCEPTED_AS_REVIEW`; reviewer, auditor, and governance actors must be distinct.
4. The IRRL append-only event chain must verify.
5. The report must bind the exact claim and dossier digest, cover the receipt's lane, and cite the exact evidence ID.
6. Reviewer, auditor, and governance actors must differ from the discovery origin and evidence submitter.

Example:

```python
from imia.idvn_irrl_integration import assess_discovery_network_with_irrl

assessment = assess_discovery_network_with_irrl(
    frozen_claim,
    lane_receipts,  # each receipt includes irrl_review_id
    required_lanes=["independent_implementation"],
    gateway=irrl_gateway,
    dossier_digest=frozen_dossier_sha256,
)
```

The returned IRRL binding proves only that the review artifact passed the configured gateway workflow and is bound to the cited evidence. IRRL's current self-attested reviewer identity does not authenticate a real-world person or organization. `ACCEPTED_AS_REVIEW` is not scientific claim acceptance; the IDVN human acceptance gate remains separate, and claim promotion remains prohibited by the review gateway.


## Signed independent-implementation receipts

The IRRL adapter also exposes `validate_signed_implementation_receipt`. It reuses the repository's Ed25519 independent-verifier receipt contract and binds the signed receipt to:

- The IDVN evidence ID and evidence actor.
- The primary run ID and candidate digest declared on the evidence record.
- The frozen claim source digest (`theorem_digest`).
- The evidence artifact digest (`output_digest`).
- The discovery origin's actor, implementation, and environment, which must differ from the verifier declarations.

The caller must supply the trusted public-key map from an external trust authority. A successful result means the receipt signature and declared bindings validate; it does not mean the validator observed execution, authenticated the real-world key holder, proved organizational independence, or verified a theorem. The result explicitly keeps `theorem_verified=false` and `claim_promotion=false`.


For integrated assessment, use `assess_discovery_network_with_trusted_authorities`. This composes the IRRL binding with a mandatory Ed25519 signed verifier receipt for every independent-implementation evidence record. The caller supplies the externally governed public-key map. Unsigned or digest-mismatched implementation records are blocked. This signed-receipt requirement applies to the implementation lane only; it does not substitute for external reproduction, formal proof review, or scientific falsification receipts.


## Signed external-reproduction packets

The trusted-authority assessment also requires a signed independent-reproduction packet for every `external_reproduction` lane record. It reuses `validate_independent_reproduction_packet` and caller-supplied verifier-key and reproduction-organization registries. The adapter cross-binds the packet to the frozen claim ID/source digest, candidate organization, verifier organization/actor, method, dependency lock, environment, execution log, and IRRL review reference.

A packet that passes is only `ELIGIBLE_FOR_EXTERNAL_REVIEW`; the adapter does not mark independent reproduction verified. A valid signature plus registry enrollment authenticates the signed packet to an enrolled key and declared scope, not the truth of execution or organizational independence. Implementation and external-reproduction lanes have separate mandatory evidence requirements and cannot satisfy each other.
