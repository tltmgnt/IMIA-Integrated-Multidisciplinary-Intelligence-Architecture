# E21 — adversarial evidence-pipeline validation

**Status:** implemented; exact-head CI and artifact inspection pending.

## Motivation

E20 repaired the SHA-256 manifest self-entry and added per-case verdict checks. E21 moves those checks into a reusable strict validator and subjects the validator itself to adversarial mutation tests. The objective is to detect evidence corruption or omission before a reproduction artifact can be accepted.

## Implementation

- `tests/drat17/validate_reproduction_evidence.py` validates E17/E18 schemas, exact corpus sizes, unique case names, expected verdict types, all three checker outcomes, zero recorded failures, and pinned reference identity.
- The validator checks each SHA-256 manifest entry against the actual file bytes, rejects malformed/duplicate entries and self-reference, and rejects missing files or digest mismatches.
- A deterministic self-test starts from valid synthetic evidence and mutates one property at a time. It must reject: a single checker verdict tamper, an expected-verdict flag tamper, a missing E17 case, a duplicate E18 case, an E18 boolean verdict tamper, a wrong pinned reference, and a missing E18 case count.
- The workflow runs the adversarial self-test and then validates the actual E17/E18 evidence plus the generated SHA256SUMS before writing the reproduction summary.

## Acceptance criteria

1. Validator self-test rejects all seven adversarial mutations and accepts the valid baseline.
2. E17 has exactly eight unique cases; all three checker verdicts match the expected verdict for every case.
3. E18 has exactly thirteen unique cases; all three boolean verdicts match the expected verdict for every case.
4. Both evidence records bind to pinned DRAT-trim commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`.
5. SHA256SUMS contains no self-entry, has no malformed or duplicate paths, and every listed file exists and hashes correctly.
6. Exact-head workflow succeeds; downloaded artifact is independently inspected and its archive and internal manifest are verified.

## Assurance boundary

E21 hardens validation of finite-corpus evidence. The mutation suite tests the validator's ability to reject selected corruptions; it is not exhaustive verification of the validator or checkers. It does not establish full DRAT compatibility, proof-system soundness, formal equivalence, or any P-versus-NP result.
