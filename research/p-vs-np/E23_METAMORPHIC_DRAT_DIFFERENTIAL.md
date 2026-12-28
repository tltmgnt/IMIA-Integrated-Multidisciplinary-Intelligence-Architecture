# E23 — metamorphic DRAT differential testing

**Status:** implemented; hosted validation pending.

## Objective

Test whether the three bounded text-DRAT checkers preserve acceptance under semantics-preserving transformations of a known unsatisfiable CNF and its DRAT proof. Each transformed pair is checked by Rust, the independent C++17 checker, and pinned DRAT-trim.

## Metamorphic transformations

- Bijective variable permutation.
- Independent variable sign flips.
- CNF clause-order permutation.
- Literal-order permutation within clauses.
- Space/repeated-space and LF/CRLF variation in the shared-profile corpus.\n- TAB-separated proof tokens are separately executed and preserved as E23-DIV-01 because pinned DRAT-trim rejects this input while both IMIA checkers accept it.

The base formula has four two-literal clauses covering all assignments to two variables. The proof adds the two complementary unit clauses using RUP and then the empty clause. Transformations are applied consistently to formula and proof.

## Reproducibility contract

- Reference: DRAT-trim commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`.
- Default seed: `20261229`.
- Default campaign: 128 generated transformations.
- Every positive-profile case records transformation metadata, CNF/proof SHA-256, and all three checker verdicts. A separate known-divergence record preserves the TAB counterexample, exact hashes, all checker outputs, classification, and disposition.
- Any rejection, timeout, or inconclusive result in the shared-profile positive corpus fails the campaign. The TAB counterexample is not counted as a pass or suppressed: its expected disagreement is validated as a quarantined reference-profile limitation.
- Evidence is written to `build/e19/e23-metamorphic-differential.json` and included in the workflow SHA-256 manifest.

## Execution

```bash
PYTHONPATH=tests/drat17 python3 -m unittest -v test_metamorphic_drat
python3 tests/drat17/metamorphic_drat.py \
  --reference /path/to/drat-trim \
  --reference-repo /path/to/drat-trim-checkout \
  --cpp build/drat17-checker \
  --rust rust/imia-cnf/target/release/imia-cnf \
  --seed 20261229 --cases 128 \
  --evidence build/e19/e23-metamorphic-differential.json
```

## Acceptance

- Unit tests establish deterministic generation and bijective transformations.
- Exactly 128 cases run in the default campaign.
- Every case is accepted by all three checkers.
- The pinned reference checkout identity is verified.\n- E23-DIV-01 reproduces the TAB separator disagreement and remains explicitly classified.
- Evidence is present in the complete SHA-256 manifest.
- Hosted exact-commit execution and downloaded artifact inspection pass.

## Assurance boundary

The pinned DRAT-trim parser in the selected reference commit rejects TAB as a proof-token separator; this is a known compatibility divergence and not evidence that TAB is invalid DIMACS whitespace. The shared positive corpus therefore uses spaces only.\n\nThis is finite metamorphic testing for a deliberately small bounded text-DRAT profile. It is not exhaustive testing, a proof of checker equivalence, unrestricted DRAT compatibility, formal verification, or a P-versus-NP result.
