# B15 — Unified Mathematical Assurance Controller

B15 composes the B11 finite-evidence dossier, B12 typed proof obligations, B13 Lean/Coq build attestation, and B14 independent mathematical review into one claim-specific gate matrix. It does not rerun their underlying computations or authenticate their upstream sources.

## Exact binding

The caller supplies one claim identifier, exact statement text, and source commit. B15 computes SHA-256 over the UTF-8 statement and requires every snapshot to match the appropriate claim, statement, and commit fields. Each snapshot's own canonical fingerprint is checked with its originating module's verifier.

## Fail-closed gates

- B11 must be fingerprint-valid and report SUPPORTED_WITHIN_DECLARED_FINITE_SCOPE for the same claim, statement, and commit.
- B12 must be fingerprint-valid, bound to the same claim and commit, and report PROOF_REVIEWED with no unresolved obligations.
- B13 must be fingerprint-valid, report FORMAL_ARTIFACT_VALIDATED, and match the exact statement digest and source commit.
- B14 must be fingerprint-valid, bound to the same claim, statement digest, and commit, and report REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE.\n- B16 provenance must have a valid verification fingerprint, a verified Ed25519 signature, and the same source commit.

Any missing, malformed, stale, mismatched, blocked, or rejected snapshot prevents acceptance. A refuted obligation or rejected independent review yields REFUTED. The controller never promotes computation alone to proof.

## Meaning and limits

REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE means only that all four supplied adapters' declared gates align for the exact claim envelope. The upstream records are caller-supplied. B16 verifies signed provenance using a configured trust store, but does not independently replay the CI workflow. Their fingerprints detect mutation, not provenance; B13's adapter does not run a proof assistant; B14's adapter does not authenticate reviewer identity or inspect referenced artifacts. B15 therefore explicitly reports theorem_truth_established_by_controller=false.

Production use still requires trusted CI provenance and signatures, independently recomputed artifacts, actual Lean/Coq kernel execution in a controlled environment, verified reviewer identity and conflicts, and expert inspection of evidence. The accepted scope must state assumptions and domain. No finite quiver benchmark or aggregate green status establishes global Nakajima geometry, quotient construction, smoothness, or a general theorem.

## API

Use evaluate_unified_mathematical_assurance(...) and verify_unified_assurance_fingerprint(...). The JSON Schema is schemas/unified-mathematical-assurance-v1.schema.json.