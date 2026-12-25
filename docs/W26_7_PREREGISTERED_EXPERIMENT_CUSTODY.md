# W26.7 — Preregistered protocols, execution receipts and blinded outcome custody

## Scope

This increment adds a versioned protocol contract, a recommendation-bound execution receipt, a blinded outcome commitment and an append-only in-memory custody ledger.

## Workflow

1. Freeze a protocol containing the research question, experiment and hypothesis IDs, primary outcome, outcome space, analysis plan, eligibility rules, stopping rule and blinding plan.
2. Verify the protocol content digest before creating an execution receipt.
3. Bind the receipt to the exact experiment ID and the recommendation digest. The recommendation must still be marked `RECOMMENDED_NOT_EXECUTED`.
4. The executor supplies its execution ID, authorization ID, environment digest and declared timestamps.
5. An outcome custodian submits the outcome payload to the commitment function. The returned receipt contains only its SHA-256 commitment and an opaque caller-supplied custody reference, not the outcome value.
6. Verify the receipt and, when authorized, compare a separately retained payload against its commitment.

## Evidence and limitations

- Protocol and receipt digests detect accidental or unauthorized content changes relative to the retained digest; they do not authenticate the author or establish trusted time.
- Execution receipts are caller declarations. They do not prove that an instrument or external experiment actually ran.
- The opaque custody reference is not an access-control system. The custodian must retain the outcome payload separately and enforce analyst/custodian separation outside this module.
- The custody ledger is in-memory only; durable, independently retained custody remains outstanding.
- Hash commitments do not establish source authenticity, measurement validity, causal effect or scientific truth.
- This module does not execute experiments, unblind outcomes, or promote claims.

## Acceptance tests

Tests cover protocol tamper detection, recommendation/protocol binding, rejection of mismatched or promoted recommendations, blinded outcome non-disclosure, payload commitment verification, receipt tamper rejection and custody-chain integrity.
