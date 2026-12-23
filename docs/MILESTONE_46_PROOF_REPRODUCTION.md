# M46 — Independent Proof Reproduction & Dependency Necessity Verification Ω

The reproduction adapter reruns an exact source artifact using the existing reviewed Lean runner, checks its original SHA-256, and gates the reported axioms against an explicit allowlist. Missing reports, unauthorized axioms, and sorryAx block review. The result records the supplied environment manifest and a digest.

## Limits
The caller must prepare and authenticate an independent environment. Manifest fields are declarations, not verified measurements. The existing runner is unsandboxed. This module does not establish environment independence, prove dependency necessity, authenticate reports, or promote claims. REVIEW_REQUIRED is not a proof certification. Lean report formats not recognized by the parser are blocked.

## Tests
Run pytest tests/test_proof_reproduction.py. Tests mock the Lean runner; actual Lean execution and independent reproduction remain outstanding.
