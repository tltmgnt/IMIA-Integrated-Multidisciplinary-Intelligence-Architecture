# E22 — seeded DRAT differential fuzzing

**Status:** implemented; exact-PR-head hosted execution and pre-upload evidence/manifest validation passed; post-upload download inspection remains unconfirmed.

## Objective

Extend E17/E18 fixed-corpus comparison with deterministic generated cases that exercise the declared bounded text-DRAT input profile. Every generated formula/proof pair is evaluated by the Rust checker, independent C++17 checker, and pinned DRAT-trim reference.

## Reproducibility contract

- Reference: DRAT-trim commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`.
- Default seed: `20261228`.
- Six case families, 32 cases per family (192 total).
- Every case records seed, family, index, expected verdict, CNF/proof SHA-256, three checker verdicts, and bounded output tails.
- Any timeout, disagreement, or expected-verdict mismatch is a failure.
- Evidence is written to `build/e19/e22-differential-fuzz.json` and included in the E19 artifact manifest.

## Case families

1. Valid empty-clause proofs with randomized whitespace and line endings.
2. Valid post-terminal records, matching the declared checker behavior after the empty clause.
3. Incomplete proofs against a satisfiable source.
4. Non-RUP additions.
5. Out-of-range proof literals.
6. Malformed and truncated proof records.

## Execution

```bash
python3 tests/drat17/differential_fuzz.py \
  --reference /path/to/drat-trim \
  --reference-repo /path/to/drat-trim-checkout \
  --cpp build/drat17-checker \
  --rust rust/imia-cnf/target/release/imia-cnf \
  --seed 20261228 --cases-per-family 32 \
  --evidence build/e19/e22-differential-fuzz.json
```

## Acceptance

- Exactly 192 cases are generated for the default parameters.
- Every case has three conclusive checker verdicts.
- Every checker verdict matches its own explicit expected verdict.
- Cases with different declared profile expectations are labelled `documented_profile_divergence`; three-way agreement is not required for those cases.
- Trailing whole-line comments after the terminal empty clause remain accepted by all three implementations; semantic records after it are rejected only by the bounded Rust profile and accepted by C++17 and pinned DRAT-trim.
- The reference checkout is exactly pinned.
- The JSON evidence is included in the SHA-256 artifact manifest.
- Hosted exact-head execution and downloaded artifact inspection pass.

## Assurance boundary

This is deterministic seeded fuzzing over six declared bounded text-DRAT families, not exhaustive fuzzing. It does not establish unrestricted DRAT compatibility, checker equivalence, formal proof, or any P-versus-NP result.


## Exact-head failure and correction

The hosted E19 run at `42296e4e9ed357914e59f030e516133c1ee045ca` passed the E17 differential (8 cases) and E18 profile corpus (15 cases), but E22 reported 23 disagreements among 192 generated cases. The failures came from an incorrect fuzz oracle: the generator assigned one expected verdict to all three checkers even for post-terminal semantic records. That contradicted the documented bounded Rust profile, which rejects semantic records after the empty clause, while C++17 and upstream DRAT-trim accept them as redundant. The generator now records per-checker expected verdicts and flags only deviations from those expectations. The deterministic unit tests explicitly cover semantic-suffix divergence and the permitted trailing-comment case. Fresh exact-head E19 reproduction and artifact inspection remain mandatory; this correction is not yet verified.


## Exact-head hosted verification record

On PR #1034 exact head `c8682589fa5806c0ce88e5edb5dee27b837a835a`, the fresh-hosted-runner E19 reproduction generated all 192 seeded cases (seed `20261228`) and reported **0 disagreements/failures**. The downstream validator consumed the E22 artifact, checked its deterministic corpus identities, per-checker expectations, CNF/proof SHA-256 digests, verdict/result alignment, and classification flags. The validator summary reported `PASS` with no failures; the complete evidence manifest was checked before the artifact was uploaded.

The final E22 test-oracle correction was CRLF-independent. The previous failing run is retained as negative evidence and was not relabelled as a pass. The PR was merged as `41f4eabef686164d95cac45537badadc87451c69`.

**Scope:** seeded deterministic fuzzing is not exhaustive; zero failures in these 192 cases does not establish unrestricted DRAT compatibility, checker equivalence, formal soundness, or a P-versus-NP result. A separate post-upload download-and-inspect action is not established by the recorded job logs and remains open.
