# Six-Problem Gap Coverage and Research Prioritization

## Purpose

Milestone 192 aggregates six problem-specific TGA gap reports, research-track
coverage, and append-only ledger evidence. It produces a deterministic
portfolio comparison and a resource-budget-constrained research queue.

The canonical portfolio includes exactly the six open Millennium Prize
problems: Riemann Hypothesis, P versus NP, Navier–Stokes, Yang–Mills, Hodge,
and Birch–Swinnerton-Dyer. Poincaré is solved and excluded from open-problem
prioritization.

## Inputs and checks

Each problem input binds a TGA report to the canonical problem ID, statement
identifier/version, and state digests. It includes one state for every
problem-specific research track, an evidence ledger, estimated resource units,
and explicit blockers. Ledger records must match the exact problem, statement
identifier, and version; evidence not linked to a current gap/obligation is
counted as unmatched.

## Metrics and ranking

Per-problem outputs include structural gap count, unresolved gaps, declared
VERIFIED evidence count, TGA structural/evidence coverage, complete research
track ratio, matched/unmatched ledger record counts, blockers, and resource
estimate.

The priority score is a transparent heuristic combining unresolved-gap
pressure (40%), evidence deficit (25%), research-track deficit (20%), and
blocker pressure (15%), divided by estimated resource units (with a minimum
denominator of one). It is a planning score—not a probability of solving a
problem, a measure of mathematical importance, or a claim that one problem is
closer to proof.

A deterministic greedy allocator selects ranked problems that fit the supplied
resource budget. This is a simple planning policy, not an optimizer for every
possible portfolio objective.

## Evidence and theorem-state boundary

A ledger outcome labeled VERIFIED is counted only as a distinct declared
evidence association with a gap/obligation. It does not reduce the unresolved
gap count or establish gap closure. The module does not authenticate the
verifier, inspect the report, validate proof semantics, or independently run
Lean. Such a label does not establish theorem proof. Metrics
are based on caller-supplied snapshots and estimates.

The report always preserves `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## API

- `ProblemCoverageInput`: one problem's TGA report, ledger, track states, and
  resource estimate.
- `evaluate_six_problem_prioritization(...)`: produces the six-problem
  portfolio coverage, ranked assessments, and budget selection.
- `validate_six_problem_prioritization_report(...)`: checks canonical problem
  coverage, assessment digests, resource-budget bound, report digest, and
  theorem-state safeguards.

## Validation

The accompanying 24 synthetic tests cover six-problem scope, partial coverage,
exact bindings, ledger evidence, prioritization determinism, budget limits,
tampering, and proof-state safeguards. Test execution and CI must be confirmed
from repository workflow results; included tests are not execution evidence.
