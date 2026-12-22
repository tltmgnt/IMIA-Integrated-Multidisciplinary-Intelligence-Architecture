# Milestone 138 — Proof-search scheduling

This module converts registered lemma candidates into a bounded, deterministic
investigation plan. It does not execute a prover, reserve compute, or accept a
mathematical claim.

## Scheduling rules

- Candidate dependencies are ordered into successive waves.
- Dependencies outside the candidate set block a task unless the caller
  explicitly supplies them in `available_prerequisites`.
- Candidate assumptions block a task unless explicitly supplied in
  `available_assumptions`.
- Any decomposition cycle blocks candidate scheduling.
- Caller controls total planned attempts and maximum tasks per wave.
- Within a wave, order is deterministic by priority score, structural impact,
  parent obligation, and candidate obligation.
- Tasks are plans only. A downstream wave must not be executed until its
  prerequisite work has independently completed; scheduling a prerequisite
  does not mean it succeeded.
- The operation is read-only. Proof validity remains `NOT_VERIFIED`.

## Output

The report separates planned tasks, blocked tasks with reasons, and candidates
deferred by the attempt budget. It preserves parent links, prerequisite IDs,
assumptions, and priority scores.

## Test

`python -m unittest discover -s tests -p test_proof_search_schedule.py -v`
