# M53 — Formal Proof Construction & Independent Verification Ω

This milestone adds a small certificate checker for the implication-only
fragment of propositional logic. It is not a general mathematical prover,
proof generator, or independently verified kernel.

## Contract

`verify(premises, goal, steps)` checks an explicit certificate against
caller-supplied premises and a goal. Formulas are nonempty atom strings or
`["implies", A, B]`. Rules are declared premises, Hilbert K and S axiom
schemas, and modus ponens using earlier zero-based step references.

- CHECKED: every step passed and the final formula equals the goal.
- INCOMPLETE: valid prefix but no final goal.
- REJECTED: malformed or invalid certificate.

A checked derivation is conditional on its declared premises and the correctness
of this implementation. It does not establish the truth of premises, a
Millennium Problem solution, or independent reproduction. No automatic promotion
of M52 hypotheses or M50 computational observations is performed.

## Example

```python
from m53_proof_kernel import verify, imp
steps = [
    {"rule": "premise", "index": 0, "formula": "P"},
    {"rule": "premise", "index": 1, "formula": imp("P", "Q")},
    {"rule": "mp", "antecedent": 0, "implication": 1, "formula": "Q"},
]
assert verify(["P", imp("P", "Q")], "Q", steps).status == "CHECKED"
```

## Assurance boundary

Record the exact premises, goal, certificate, checker version and result with
the research claim. Independent reproduction requires a separate verifier and
recorded execution by an independent party; this module does not provide it.
A computational observation remains an observation, not a proof of a general
statement. Other mathematical languages and inference rules are unsupported.

Run `python -m pytest tests/test_m53_proof_kernel.py` and the repository CI.
Tests cover valid inference, malformed certificates, wrong premises, incomplete
goals, unsupported rules and tampering. CI results must be checked separately.
