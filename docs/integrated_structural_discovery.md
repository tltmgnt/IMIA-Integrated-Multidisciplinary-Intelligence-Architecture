# Milestone 140 — Integrated structural discovery engine

This milestone composes existing IMIA components into one read-only pipeline:

1. Validate the proof-obligation registry.
2. Build the dependency frontier.
3. Analyze structural gaps and downstream impact.
4. Assess proposed decompositions and unresolved assumptions.
5. Rank reachable investigations using caller-supplied estimates.
6. Generate candidate lemmas from exact registered child statements.
7. Produce a bounded dependency-aware schedule.
8. Validate and count the supplied candidate-refinement history.

## Output

`DiscoveryPipelineReport` preserves each component report rather than
flattening or hiding its evidence. It includes frontier layers, gaps,
decomposition cycles and assumptions, priority ranking, candidate report,
search schedule, and refinement-history count.

## Safety and verification boundaries

- This is a structural plan, not an execution record.
- Candidate statements are copied from registered obligations; no theorem
  statements are invented or rewritten.
- Proposed decompositions do not establish logical implication.
- Priority estimates and caller-declared prerequisite/assumption availability
  are inputs, not independently verified facts.
- Existing obligation state and evidence are not modified.
- Refinement history is validated, not used to promote a candidate.
- Overall status is `STRUCTURAL_PLAN_ONLY`; proof validity remains
  `NOT_VERIFIED`.

## Test

`python -m unittest discover -s tests -p test_structural_discovery.py -v`
