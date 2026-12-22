# Milestone 25 — Autonomous Mathematical Counterexample Discovery & Falsification Engine Ω

## Objective
Operationalize the existing finite-domain integer counterexample engine as a batch falsification campaign with independent witness rechecking, per-case provenance, and persistent registry evidence.

## What executes
The campaign runner calls `imia.counterexample_engine.search_counterexamples` for each declared case. That engine exhaustively enumerates the finite integer Cartesian product subject to encoded linear-integer assumptions and tests whether the encoded claim is false. A found witness is passed to `verify_counterexample_result` before the campaign labels it a verified counterexample to the encoded specification.

## Statuses
- `COUNTEREXAMPLE_FOUND`: finite-domain witness found and integrity/witness recheck passed.
- `NO_COUNTEREXAMPLE_WITHIN_BOUNDS`: finite declared domain exhausted without a witness.
- `SEARCH_INCOMPLETE`: budget exhausted before domain exhaustion.
- `SEARCH_INVALID`: malformed specification or invalid result.

Campaign aggregation preserves every case. A discovered counterexample takes precedence; otherwise invalid or incomplete cases prevent a clean bounded-search conclusion.

## Evidence and governance
Each case records its specification digest, underlying engine result and digest, witness recheck, and status. Campaign evidence is stored in ProofRegistry, serialized, validated, and retained across registry updates. Registration does not reject a claim, alter claim status, or promote TECT-X.

## Scope limits
The engine supports bounded finite-domain integer linear relations only. It is not a general mathematical solver and does not call Z3, Lean, SMT, nonlinear arithmetic, real analysis, or symbolic algebra. A counterexample falsifies the encoded claim under encoded assumptions; humans must determine whether that encoding matches the intended theorem. No witness in a finite domain is not an unbounded proof.

## Validation
Ten tests are authored. Run `pytest tests/test_mathematical_falsification.py tests/test_counterexample_engine.py` and the full suite in CI. This PR does not claim those tests have been executed.
