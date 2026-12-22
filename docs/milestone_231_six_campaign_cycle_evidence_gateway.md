# IMIA Milestone 231 — Six-Campaign Execution and Evidence Gateway

## Objective
Provide auditable records for the next stages of the coordinated six-campaign
research cycle: preregistration, submission of experiment execution records,
evidence assessment, independent reproduction references, and human
adjudication.

## Implemented record lifecycle
1. Preregistration is bound to a cycle digest, campaign, approved candidate,
   versioned hypothesis, protocol reference and digest, baseline, metrics,
   acceptance thresholds, control strategy, researcher, distinct reviewer,
   and allocation approval reference.
2. Execution submissions are bound to a preregistration digest and include
   timestamps, environment/configuration digests, resource-consumption
   reference, raw-result references, deviations, errors, and actor reference.
3. Evidence assessment distinguishes MISSING, UNVERIFIED,
   STRUCTURALLY_VALID, INDEPENDENTLY_REPRODUCED, REJECTED, and INCONCLUSIVE.
4. Counterexample references and limitations are retained.
5. Human adjudication records a distinct decision, rationale, reviewer, and
   timestamp. A learning record is approved only when the evidence is marked
   independently reproduced and a human explicitly accepts it.

## Six-campaign scope
The gateway accepts only campaigns and candidates that are present in the
Milestone 230 cycle and marked READY_FOR_PREREGISTRATION. The cycle planner
continues to include all six campaigns, including blocked campaigns.

## Boundaries
This module does not launch experiments, run external compute, authenticate
the identity of researchers/reviewers, retrieve or validate external artifact
contents, or independently reproduce results. References and attestations
are submitted by callers and are not authentication. Structural validity is
not independent reproduction. Human approval for learning is not proof
verification. The Millennium Problem theorem states remain
NOT_VERIFIED / NOT_ASSESSED and no claim state is mutated.

## Synthetic tests
Twelve synthetic tests are authored for campaign/candidate gating, reviewer
separation, timestamp order, artifact requirements, evidence-state separation,
counterexample retention, human adjudication, digest integrity, and proof
state invariants. Test execution is not asserted here.
