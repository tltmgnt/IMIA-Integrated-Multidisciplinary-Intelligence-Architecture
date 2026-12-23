# IMIA-EHS-001 package

This archive contains the proposed IMIA Master Matrix of All Eventualities as a versioned engineering specification.

## Contents
- `docs/IMIA-EHS-001.md` — full specification and all 10 event matrices, GSI, outcomes, flow, audit requirements, and architectural principles.
- `schemas/event-record.schema.json` — JSON Schema for the universal event/audit record.
- `diagrams/master-decision-flow.mmd` — standalone Mermaid decision-flow source.

## Important status note
This is a specification package. It does not claim that the listed capabilities have been implemented in the IMIA software repository.

## Suggested next engineering step
For every matrix row, define:
1. detection rule and input contract;
2. response policy and idempotency behavior;
3. allowed state transition;
4. required provenance and audit fields;
5. unit/integration/adversarial test;
6. acceptance criterion and human-review policy.
