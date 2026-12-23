# M47 — Autonomous Proof Dependency Analysis & Lemma Necessity Ω

Analyze a caller-declared dependency DAG in deterministic prerequisite order, then run separately reviewed baseline and lemma-removal variants through M46's reproduction gate. The experiment budget bounds the number of variants (plus one baseline).

## Interpretation
A passing variant is a candidate for review, not a proof of redundancy: the variant may still use the lemma indirectly or change the statement. A blocked variant is not proof of necessity. A blocked baseline prevents variant execution. Graphs are caller-declared, not extracted from Lean. Unreachable nodes and untested lemmas are reported.

Each job supplies M46 reproduce arguments. The caller must review the theorem statement and removal changes, prepare a controlled Lean environment, and authenticate evidence. The runner is unsandboxed. No claim is promoted and no logical necessity is established. Independent reproduction and actual dependency extraction remain outstanding.

## Tests
Run pytest tests/test_proof_dependency_analysis.py. Tests use mocked reproduction and do not execute Lean.
