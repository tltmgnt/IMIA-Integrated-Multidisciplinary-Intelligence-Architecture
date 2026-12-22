# Milestone 217 — Adaptive Research Feedback Controller

## Objective
Compare allocation expectations with caller-supplied research observations and emit
bounded, deterministic feedback for the six Millennium Problem campaigns.

## Inputs
Each observation records a task ID, unique observation ID, source revision,
evidence reference, timestamp, expected/actual evidence yield, expected/actual
resource units, and blocker-resolution status. Historical observations are supplied
oldest-to-newest and are append-only from the controller's perspective.

## Control rule
- Evidence yield is constrained to [0, 1].
- Yield delta is actual minus expected.
- Resource efficiency is expected resource units divided by actual resource units.
- A low-yield streak counts consecutive observations below a configurable ratio.
- A task is flagged stalled only when the streak reaches its threshold and the
  latest observation says its blocker remains unresolved.
- Priority adjustment is transparent and bounded to [-10, +10]. A stalled task
  receives an additional bounded penalty.
- Recommendations are advisory. The controller does not rewrite the Milestone 216
  allocation plan; callers may feed revised task scores into a new allocation run.

## Trust and safety boundaries
The caller is responsible for authenticating observation sources and verifying
evidence references. A non-empty reference is provenance metadata, not proof that
the referenced artifact is genuine or correct. The controller performs no external
evidence verification and does not independently measure yield or resource use.

The report always preserves:
- proof_validity = NOT_VERIFIED
- theorem_resolution = NOT_ASSESSED
- claim_state_mutated = false

Research activity, favorable metrics, or a resolved workflow blocker cannot establish
a mathematical proof or resolve a Millennium Problem.

## Tests
Thirteen synthetic tests cover yield/efficiency calculations, repeated low yield,
recovery, unobserved tasks, unknown tasks, duplicate IDs, finite values, provenance
requirements, bounded adjustments, proof-state invariants, digest integrity, and
invalid thresholds.

## Limitations
This is a feedback and prioritization aid, not an autonomous scientific evaluator.
Input quality, source authentication, evidence correctness, and causal interpretation
remain external responsibilities. Resource efficiency is a descriptive ratio, not
a causal estimate.
