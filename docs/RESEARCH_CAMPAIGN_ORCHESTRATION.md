# IMIA Milestone 26 — Autonomous Research Campaign Orchestration Ω

## Objective
Turn selected projects from an IMIA research portfolio report into traceable campaign plans, then execute approved experiments through the existing reproduction interface.

## Workflow
1. Validate a Milestone 25 portfolio report and require exactly one campaign plan for each selected project.
2. Validate every experiment's manifest with the existing ReproductionEngine contract.
3. Record a proposed campaign and experiment plan in an append-only event ledger.
4. Submit a campaign approval request to a deployment-provided governance adapter.
5. Require an accepted receipt bound to the campaign ID, explicit APPROVE_EXECUTION decision, reviewer, and receipt ID.
6. Execute only approved experiments through ReproductionEngine and record the resulting reproduction run ID, status, output digest, and hash.
7. Inspect campaign state and verify the campaign event ledger.

## State model
PROPOSED → APPROVED → PARTIALLY_EXECUTED → EXECUTION_RECORDED.

A reproduction run can be REPRODUCED, FAILED, or INCONCLUSIVE. These are execution outcomes, not claim-state transitions.

## Safety and assurance boundaries
- This module does not execute manifest-provided code; ReproductionEngine delegates to a deployment-provided runner.
- Runner isolation, resource limits, provenance enforcement, and executor identity remain deployment responsibilities.
- Governance approval is delegated to a callback. The module validates receipt fields but does not authenticate the reviewer or cryptographically verify the receipt.
- ReproductionEngine's REPRODUCED status means the observed output digest matched the declared expected digest; it is not independent scientific replication.
- Campaign execution does not register evidence, adjudicate scientific truth, or change claim state.
- Campaign event hash chaining is tamper-evident, not tamper-proof.
- The current implementation is campaign orchestration, not an autonomous multi-agent scheduler or background daemon. Human approval is required before execution.

## Files
- `src/imia/research_campaign_orchestrator.py`
- `tests/test_research_campaign_orchestrator.py`
