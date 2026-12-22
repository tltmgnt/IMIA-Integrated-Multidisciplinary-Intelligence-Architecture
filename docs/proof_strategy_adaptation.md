# Automated Proof-Strategy Adaptation

## Purpose

Milestone 167 registers alternative proof strategies against exact candidate,
statement/source versions, and proof-obligation scopes. It records observations
from upstream research/execution systems and emits deterministic planning
recommendations.

## Workflow

1. Register a strategy with candidate identity, exact statement binding,
   method description, and declared proof obligations.
2. Record strategy observations as PROMISING, FAILED, INCONCLUSIVE, etc.,
   with SUPPORTS, CONTRADICTS, or NEUTRAL evidence polarity.
3. Reassess against current statement/source bindings and currently available
   proof obligations.
4. Block stale, superseded, or out-of-scope strategies.
5. Rank recommendations deterministically and preserve failed alternatives.

## Scoring

The transparent heuristic combines supporting-observation obligation coverage,
support count, contradiction count, failed observations, and recorded resource
units. It is a prioritization heuristic—not a probability of success, proof
quality score, or estimate that a theorem is close to being proved.

## Limitations

Observations and evidence digests are caller-supplied references. This module
does not inspect artifacts, generate tactics, search proof terms, execute Lean,
authenticate runners, or validate mathematical arguments. A PROMISING result
means only that the supplied observations make the strategy a planning
candidate. Contradictions remain visible and can make a strategy INCONCLUSIVE.

All reports preserve `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.
