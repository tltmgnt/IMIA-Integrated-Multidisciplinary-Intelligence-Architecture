# IMIA Milestone 229 — Verified Learning and Cross-Problem Resource Allocation

## Purpose
Connect the Milestone 227 strategy portfolio and Milestone 228 feedback to a bounded, auditable resource-allocation proposal across the six Millennium Problem campaigns.

## Independent learning gate
A priority adjustment from Milestone 228 is eligible to influence allocation only when a candidate has a corresponding independent-learning attestation containing:
- candidate and experiment identifiers;
- reported outcome and evidence reference;
- independent reproduction reference;
- exact source observation IDs from the Milestone 228 feedback record;
- independent reviewer reference;
- independence-attestation reference;
- counterexample references when applicable.

A declared attestation is still caller-supplied metadata. This module does not authenticate identities, inspect evidence, or establish that reproduction was genuinely independent. The gate is a structural requirement, not a trust oracle.

## Allocation behavior
- Starts from the source strategy's selected candidates and estimates.
- Uses only feedback priority deltas that were explicitly approved in Milestone 228 and are directionally supported by an independent-learning attestation.
- Ranks candidates deterministically by adjusted priority per estimated cost.
- Enforces global budget, global duration, candidate-count, and optional per-campaign cost/duration limits.
- Preserves proposed, deferred, and blocked candidate records with rationale.
- Requires a separate explicit allocation approval to populate approved candidate IDs.
- Does not execute purchases, spend funds, reserve staff time, launch experiments, or mark tasks complete.

## Integrity and safeguards
- Binds source strategy and feedback portfolio SHA-256 digests.
- Hashes the independent-learning attestations.
- Rejects duplicate attestations, unknown candidates, malformed counterexample records, unrelated source observation IDs, non-finite resource limits, and source mismatch.
- Preserves `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Validation
Fourteen synthetic tests are authored for reproduction gating, approval separation, global/campaign limits, source binding, duplicate rejection, digest integrity, and proof-state protection. Test execution must be confirmed separately.
