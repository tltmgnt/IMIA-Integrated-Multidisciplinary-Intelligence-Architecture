# W8.6–W8.9 main-branch reconciliation inventory

**Status:** baseline manifest only; no source code is ported by this change.

This document freezes the target and source Git trees for the integration work tracked in [issue #645](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/issues/645).

- Target: `main` at `b3b1603b7ffb7586927a407f65b524523ff3fabc`
- Source: `feature/w8-9-durable-session-recovery-rebased` at `f325e0886548544c699e55981fcd74ee559cfb74`
- Target tree: `7578f08cb2faf433c4c739785bfe3387b76905a6`
- Source tree: `222b995ba676976801e488445b86111db0df8292`

## Tree comparison

| Measure | Count |
|---|---:|
| Tracked blobs on target | 815 |
| Tracked blobs on source | 736 |
| Source-only paths | 86 |
| Target-only paths | 165 |
| Shared paths with identical blobs | 622 |
| Shared paths with different blobs | 28 |

The complete per-path SHA inventory is in `integration/w8-main-reconciliation-v1.json`.

## Interpretation

This is not a clean fast-forward or a narrow W8.9 change. The source and target have substantial independent content. Shared-path differences include CI workflows, dependency configuration, CLI, research planner, learning engine, orchestrator, policy, cycle assurance and tests.

The manifest is evidence of file-level divergence only. It does not determine semantic equivalence, which implementation is correct, or whether one branch's changes can safely replace another's.

## Required integration method

1. Review each changed shared path semantically and preserve both branches' required behavior.
2. Keep the current target branch as the integration base.
3. Port W8.7 dashboard, W8.8 durable event/artifact persistence, and W8.9 checkpoint/session recovery in dependency order.
4. Reconcile W8.6 learning/planner/orchestrator behavior against existing target-branch code rather than duplicating it.
5. Validate every port on its exact PR head; require fresh-process recovery and fail-closed/no-auto-dispatch tests before acceptance.

No merge, cherry-pick, force-push, or branch rewrite is performed by this baseline inventory.
