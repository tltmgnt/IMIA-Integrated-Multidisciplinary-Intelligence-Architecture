# M77 — Cross-Campaign Adjudication Gate Ω

## Purpose

M77 adds a fail-closed gate between automatically generated cross-campaign hypotheses and human expert review.

## Required conditions

1. The hypothesis is a `PROPOSED` cross-campaign structure hypothesis.
2. At least two distinct campaigns, supporting primary run IDs, and linked evidence IDs are present.
3. Every supporting run has `MATCHED_OUTPUT` reproduction assurance.
4. A versioned human review record explicitly approves scope equivalence.
5. The review audits domain definitions, completes adversarial review, and covers every campaign and evidence item.

## Decisions

- `BLOCKED`: one or more prerequisites are missing or invalid; proposed status remains unchanged.
- `READY_FOR_EXPERT_ADJUDICATION`: prerequisites are present; proposed status may advance only to `UNDER_REVIEW`.

## Assurance boundary

This gate validates review metadata and coverage, not reviewer identity or expertise. A digest is an integrity fingerprint, not a signature. Matching outputs do not establish scientific independence. The gate cannot issue `SUPPORTED`, `REPRODUCED`, or theorem-verified status.
