# M40 — Autonomous Mathematical Proof Search & Lemma Discovery Ω

## Purpose

M40 adds a bounded proof-search controller over an explicitly supplied set of
Lean tactic/proof candidates. It retains each attempt and binds it to exact
candidate and theorem-prefix hashes, execution identity, declared Lean version,
Mathlib revision, stdout/stderr, return code, and timeout outcome.

## Execution model

1. The caller supplies a theorem prefix ending at the proof hole.
2. The caller supplies an ordered finite strategy set. Each strategy contains
   concrete Lean source and optional references to declared lemma candidates.
3. The caller may also supply explicit subgoal records and lemma-candidate
   records. These are tracked as declared planning inputs; M40 does not infer
   formal subgoals from natural-language prose.
4. The engine tries strategies in order, bounded by max_attempts and a per-run
   timeout. It stops at the first successful Lean invocation.
5. Every attempted strategy is retained as COMPILED_CANDIDATE,
   REJECTED_BY_LEAN, or TIMED_OUT. If the budget truncates the supplied set,
   the result is SEARCH_BUDGET_EXHAUSTED.

## Acceptance boundary

A successful Lean invocation means only that the encoded source compiled in the
invoked environment. It does not prove that the encoded theorem matches the
scientific hypothesis, nor that assumptions are appropriate. A compiled
candidate remains CANDIDATE_COMPILED_REVIEW_AND_REPLAY_REQUIRED and must pass
M39 exact-artifact independent replay and mathematical review. No theorem or
claim registry is mutated, and theorem_verified remains false.

## Security and limitations

The repository Lean runner is not a sandbox. Execute only trusted source in a
controlled environment. Search is deterministic over caller-supplied candidates,
not an unrestricted tactic synthesizer. Lemma statements and dependency IDs are
provenance metadata; their logical validity must be checked by Lean in the actual
proof context. The engine does not claim a Millennium Prize solution.

## Tests

The test module authors 12 tests for first-success behavior, failure/timeout
retention, bounded budgets, invalid references, deterministic metadata binding,
and the theorem-acceptance boundary. Test execution is not claimed here.
