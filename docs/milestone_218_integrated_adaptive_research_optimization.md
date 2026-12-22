# Milestone 218 — Integrated Adaptive Research Optimization Engine

## Objective
Compose Milestone 216 allocation and Milestone 217 feedback into one repeatable,
content-addressed research-planning cycle.

## Cycle
1. Build an initial dependency-aware allocation from explicit tasks and capacities.
2. Evaluate caller-supplied observations against the initial plan.
3. Convert bounded feedback into small urgency adjustments; reduce feasibility for
   repeatedly low-yield tasks whose blockers remain unresolved.
4. Re-run the allocator with the same resource capacity and explicit completion ledger.
5. Seal the cycle with a digest linking both plans and the feedback report.

## Completion and state controls
A task is completed only when its ID is explicitly supplied in completed_task_ids.
An observation, blocker-resolution flag, favorable yield, or allocation decision does
not mark a task complete. The completed-task ledger is identical in both plans.

Proof state remains NOT_VERIFIED / NOT_ASSESSED and claim_state_mutated=false.
The engine does not establish theorem validity, independently verify evidence, or
execute experiments.

## Iteration chain
The first cycle has iteration=1 and no parent digest. Later cycles require a lowercase
64-character SHA-256 parent_cycle_sha256, allowing callers to link cycles. This
reference is integrity metadata, not an authentication mechanism.

## Feedback transformation
Priority adjustments are bounded by Milestone 217. Urgency changes by adjustment/50,
so a maximum adjustment moves urgency by at most 0.20. A stalled task receives a
0.10 feasibility reduction, clamped to [0,1]. Unobserved tasks retain their original
scores. The allocator is rerun rather than manually changing allocation decisions.

## Tests
Thirteen synthetic tests cover stage composition, positive and negative feedback,
stall response, explicit completion semantics, iteration-chain validation, report
integrity, proof-state invariants, and unobserved-task behavior.

## Limitations
The controller is deterministic and rule-based, not a globally optimal scheduler.
Inputs and observations are caller supplied; provenance references are not
cryptographically authenticated. Resource capacity and usage units must be consistent.
