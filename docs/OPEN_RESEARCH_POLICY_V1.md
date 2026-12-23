# Open-ended research independence and evidence-governed discovery boundary v1

Schema: `imia.open-research-policy.v1`

## Purpose

This contract prevents evidence governance from becoming a gate on the intellectual
scope of IMIA's internal research. Missing, unknown, hypothesized, contradictory or
unverified evidence does not by itself prohibit exploration, hypothesis generation,
theory competition, experiment design, internal experiments, contradiction
investigation, cross-domain search or hypothesis revision.

## Three independent decisions

1. **Research permission:** whether an investigation may proceed. Epistemic
   uncertainty is not a denial reason for exploratory actions.
2. **Operational permission:** whether resource limits, safety restrictions and
   approval requirements permit execution. External, sensitive, irreversible or
   physical-world effects can require explicit approval.
3. **Knowledge acceptance:** whether a result may be promoted into a supported
   knowledge state. Promotion is separate from exploration and requires a declared
   supported evidence state.

Approval to execute an action does not establish scientific support. Computational
replay does not establish scientific truth. A declared supported state is an input
to this policy, not an independent validation of the underlying evidence.

## Implemented contract

`ResearchRequest` declares action, estimated cost, evidence state and consequential
execution flags. `OpenResearchPolicy` sets a resource ceiling and approval rules.
`evaluate_research_request` returns an explicit decision and indicates whether an
epistemic evidence gate was applied.

The default policy permits internal exploratory actions within the resource budget.
It requires approval for declared external effects, sensitive actions, irreversible
actions and physical-world actions. Knowledge promotion is denied unless its
evidence state is one of COMPUTATIONALLY_SUPPORTED, FORMALLY_VERIFIED,
EXPERIMENTALLY_SUPPORTED or INDEPENDENTLY_REPLICATED.

## Non-goals and limitations

- This is a policy contract, not an autonomous planner, sandbox, permission broker,
  resource meter or enforcement boundary around arbitrary code.
- Callers must truthfully classify action effects and estimated costs.
- The module does not authenticate evidence or independently validate evidence states.
- The policy does not guarantee unrestricted access to data, tools or compute.
- It does not relax legal, security, privacy or safety controls.
- It does not establish mathematical proof, experimental validity or scientific truth.

## Acceptance tests

- Unknown, hypothesized and contradicted findings remain eligible for internal
  exploratory investigation.
- Promotion is separately denied for unsupported evidence states.
- Consequential external actions require approval under the default policy.
- Resource limits apply independently of epistemic status.
- Approval does not change epistemic status or establish truth.
