# B12 — Claim-Level Proof-Obligation Engine

B12 complements the existing lightweight proof-obligation registry without
replacing its public API. The new engine adds typed evidence records, exact
commit binding, duplicate-ID checks, dependency-graph cycle detection, claim
state evaluation, and a canonical content fingerprint.

## Evidence categories

- formal_proof: a supplied formal proof artifact; requires a separate human
  proof review before its obligation is marked reviewed.
- human_proof_review: review metadata for an obligation, bound to the target
  source commit.
- computation: finite or numerical evidence; never discharges a theorem.
- assumption: records a hypothesis; it is not derived.
- literature: provenance for cited prior work.
- counterexample: a reviewed, commit-matched counterexample marks the claim
  REFUTED.
- counterexample_search: records a search; absence of a found counterexample
  is not proof.

## Claim states

OPEN obligations keep the claim BLOCKED. Reviewed computation yields
COMPUTATIONALLY_SUPPORTED, not proved. A formal artifact without human review
yields PROOF_REVIEW_REQUIRED. The tracker reports PROOF_REVIEWED only when all
obligations have qualifying evidence and a commit-bound review record exists.
This status describes the supplied review process; it is not an automatic
machine-checked theorem certificate.

## Integrity and limits

Evidence must identify an artifact digest and source commit. Evidence from a
different commit cannot discharge the current obligation. The SHA-256 record
fingerprint detects content mutation but does not authenticate evidence,
reviewer identity, signatures, or immutable storage.

Formal proof artifacts require independent validation of the proof assistant
kernel, build, imported dependencies, and exact theorem statement. A finite
matrix experiment cannot discharge a global Nakajima quiver-variety theorem.

## Compatibility

The existing imia.proof_obligations registry remains unchanged. This additive
engine is exposed through evaluate_claim_obligations and
verify_claim_obligations_fingerprint in imia.proof_obligation_engine.
