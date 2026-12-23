# M45 — Verified Lemma Composition & Proof Dependency Binding Ω

M45 converts caller-supplied lemma proof terms into ordered local Lean hypotheses and a root proof term. It binds each lemma to the matching M44 accepted search evidence and proposition digest, checks dependency order, and binds the root proposition before delegating artifact construction and verification to M41.

## Usage
Call compose_term with an M44 execution, ordered lemmas (goal_id, name, proposition, proof_term), and a root_term. Use verify_composition with the exact root proposition, candidate, reviewed specification, controlled Lean project and fresh relative artifact path. The reviewed specification must match the generated source hash. See M41 for specification requirements.

## Limits
Evidence hashes establish integrity of supplied data, not authenticity. A trusted reviewer must validate the M44 execution and proof terms and approve the exact source. The lemma terms are supplied anew, not extracted from M44 proof artifacts. The Lean root artifact checks the supplied terms together; the root may ignore local hypotheses. This is not proof of semantic equivalence to an informal claim, actual dependency use, independent reproduction, or a solution to a Millennium Prize Problem. The Lean runner is unsandboxed. No automatic claim promotion occurs.

## Tests
Run pytest tests/test_lemma_composition.py. Tests cover binding and rejection paths with synthetic evidence; they do not execute Lean. Independent reproduction and real Lean integration remain required.
