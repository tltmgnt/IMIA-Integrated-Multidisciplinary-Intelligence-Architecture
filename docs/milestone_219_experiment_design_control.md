# IMIA Milestone 219 — Experiment Design, Preregistration & Execution Control

## Objective

Convert a validated Milestone 218 candidate hypothesis into a digest-bound experimental
protocol, require independent-role review and applicable ethics clearance, record
external preregistration metadata, and evaluate execution readiness.

## Protocol requirements

A protocol records research design, independent and dependent variables, controls,
measurement methods and units, sample-size/power rationale, statistical analysis,
randomization/blinding, inclusion/exclusion criteria, missing-data policy, stopping
rules, predicted observations, rejection conditions, competing explanations, safety
and ethics considerations, data/code management, and independent replication plan.

Predictions, rejection conditions, and competing explanations are inherited from the
source hypothesis and bound to its SHA-256 digest.

## Review and approval gates

- Required approving roles: domain expert, methods reviewer, statistician.
- At least two distinct organizations must be represented among approving reviewers.
- Any REVISE or REJECT decision blocks approval.
- Ethics state must be APPROVED or explicitly NOT_REQUIRED.
- Ethics determination references and reviewer receipts are recorded but not
  cryptographically authenticated by this module.

## Preregistration and execution readiness

External registry name, record ID, timestamp, immutable URI, and receipt reference are
captured as supplied metadata. This module does not contact or authenticate an external
registry. A matching protocol digest is required.

Only an approved assessment plus matching preregistration metadata yields
READY_FOR_EXECUTION. This is a readiness decision, not evidence that execution occurred
or that a real-world execution authorization was granted by an institution.

## State and evidence boundaries

- Draft protocol is not a preregistered protocol.
- Review receipts are untrusted assertions until independently authenticated.
- Registry metadata is NOT_VERIFIED until checked against the external registry.
- No experiment, simulation, data collection, or independent replication is executed.
- No scientific finding is claimed; proof validity remains NOT_VERIFIED.
- Human and institutional approval remain external responsibilities.

## Files

- `src/imia/experiment_design_control_219.py`
- `tests/test_experiment_design_control_219.py`
- `docs/milestone_219_experiment_design_control.md`
