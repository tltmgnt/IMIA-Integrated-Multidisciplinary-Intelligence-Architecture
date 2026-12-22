# Milestone 137 — Lemma candidate generation

This milestone extends the existing draft-candidate intake with a second,
registry-backed path: `generate_obligation_lemmas`.

## Generation contract

- Candidate statements are copied exactly from registered child obligations.
  The source digest is preserved; no new mathematical statement is fabricated.
- Only decomposition proposals reachable from the selected root are assessed.
- A child without a registered obligation is excluded and listed explicitly.
- Parent estimates are optional and caller supplied. Missing estimates are
  reported and receive a zero priority score.
- Candidate ordering is deterministic by priority, structural impact, parent
  identifier, and lemma identifier.
- Assumptions and cycle paths from the decomposition assessment are retained.
- The operation is read-only and preserves obligation states and evidence.

## Verification boundary

A candidate child statement is not thereby a lemma of its parent. The system
does not establish the implication
`A ∧ L₁ ∧ … ∧ Lₙ → T`. The result is marked
`CANDIDATE_ONLY` and `NOT_VERIFIED`; independent formalization and proof
checking remain required.

## Test

`python -m unittest discover -s tests -p test_lemma_candidates.py -v`
