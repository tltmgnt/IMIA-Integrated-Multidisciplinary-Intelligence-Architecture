# IMIA Agentic PR Repair Campaign: #1191–#1201

**Status:** deterministic campaign decision engine implemented; GitHub observer remains an injected read-only adapter. No GitHub write, commit, push, merge, close, or scientific-claim acceptance is performed by this module.

## Mission and current lineage

Coordinate the lifecycle and evidence audit for PRs #1191 through #1201. The campaign agent observes each PR, binds check evidence to its exact head SHA, applies deterministic TECT gates, and emits a hash-bound decision report. Model output is advisory only. A non-author GitHub approval is not proof that the reviewer is independent of the patch worker; the trusted host must establish that identity separation before review status can be PASS. If branch-protection required checks cannot be read, the campaign records a required-check-policy gap and refuses acceptance.

| PR | Purpose | Campaign treatment |
|---|---|---|
| #1191 | Evidence-driven repair controller and UEE crosswalk | Foundation |
| #1192 | Host-governed execution and independent acceptance | Depends on #1191 |
| #1193 | Earlier root-signed IDVN policy | Superseded by #1199; never merge stale alternative |
| #1194 | Earlier model planner/sandbox draft | Superseded by #1195 |
| #1195 | Model planner and sandbox executor | Depends on #1192 |
| #1196 | Connected planner and isolated executor | Follow-on to #1195 |
| #1197 | Capability and novelty documentation | Documentation increment |
| #1198 | IMIA research application | Application increment |
| #1199 | IDVN signed policy mainline integration | Current IDVN policy increment |
| #1200 | Read-only exact-head PR evidence intake | Evidence collection increment |
| #1201 | Durable run journal and TECT repair orchestration | Depends on #1200 |

This catalog describes PR intent and lineage. It does not imply that each component is independently deployed or that scientific claims are accepted.

## End-to-end algorithm

1. **Scope lock:** accept exactly PR numbers 1191–1201 in ascending order. Reject partial, reordered, or expanded campaigns.
2. **Observe:** a read-only GitHub adapter returns PR state, draft flag, base/head SHAs, merge metadata, check-runs, branch-protection required-check policy, and review metadata.
3. **Validate identity:** require repository and PR number to match the requested target. Validate commit SHAs and merged/closed metadata. Reject malformed or inconsistent observations.
4. **Freshness and completeness filter:** only check-runs whose head SHA equals the currently observed PR head can contribute to success. The required-check set must be retrieved from trusted branch-protection policy; if unavailable, acceptance is blocked. Stale evidence is ignored.
5. **Lifecycle decision:**
   - Merged: verify exact-head checks and a distinct independent review. A non-author PR approval is only an approval signal, not proof of reviewer/worker separation. Missing evidence becomes a gap, not a success.
   - Closed, unmerged: preserve closure; audit disposition; never auto-reopen.
   - Open, superseded: recommend human-confirmed closure; never merge the stale alternative.
   - Open, no exact-head checks: wait for evidence.
   - Open, pending checks: poll; do not patch or merge.
   - Open, failed checks: retrieve each failed job's logs, diagnose, and prepare a constrained repair proposal.
   - Open, all checks green: require independent review before the human merge gate.
6. **Root-cause diagnosis:** apply ordered deterministic log signatures for timeout, resource exhaustion, lint, dependency, syntax, assertion, permission, and external infrastructure failures. Unknown or ambiguous logs return ESCALATE with no invented root cause.
7. **Patch planning:** model output is a hypothesis and diff proposal only. Compare hypotheses with tracebacks, changed lines, tests, and repository history. Reject unsupported causes and out-of-scope paths.
8. **Host authorization:** require a separate approval bound to repository, PR, exact base SHA, allowed paths, diff budgets, expiry, and worker identity. Model output cannot authorize itself.
9. **Sandbox execution:** use the existing host-governed isolated executor, fixed host-selected commands, network disabled, no secrets mounted, resource/time/output bounds, and no unsandboxed fallback.
10. **Validation:** run the targeted failing test, affected module, relevant integration tests, full suite, static analysis, and required PR workflows. Bind every result to the resulting exact head SHA.
11. **Adversarial review:** a distinct reviewer checks minimality, regressions, security, provenance, test coverage, and whether the patch addresses the diagnosed cause.
12. **TECT-X decision:** software-repair acceptance requires all required exact-head checks and independent review to pass. Otherwise REVALIDATE, REJECT, ESCALATE, or BLOCK.
13. **Merge gate:** merge is separate and human-authorized. Re-fetch the PR and checks immediately before merge. If head changed, invalidate approval and downstream evidence.
14. **Post-merge audit:** verify merge SHA and mainline state; inspect post-merge workflows. Distinguish startup failures from source/test failures.
15. **Journal:** append observations, plans, decisions, execution receipts, check evidence, reviews, and disposition to the hash-chained journal. Append failure blocks external progression while preserving in-memory evidence.

## Deterministic decision table

| Condition | Decision | Next action |
|---|---|---|
| PR identity or SHA malformed | BLOCK | Correct observation source; stop |
| Check head differs from current PR head | Ignore stale evidence | Recollect exact-head evidence |
| Required check queued/in progress | WAIT_FOR_CI | Poll; no patch/merge |
| Exact-head check failed | DIAGNOSE_FAILURES | Fetch logs and establish root cause |
| Failure log missing or ambiguous | ESCALATE | Human diagnosis |
| Merged; checks absent/stale/failed | MERGED_EVIDENCE_GAP | Post-merge audit; no verified claim |
| Merged; checks pass; review absent | MERGED_REVIEW_GAP | Independent review |
| Merged; exact checks and review pass | VERIFIED_MERGED | Accept software-repair scope only |
| Open; checks pass; review absent | READY_FOR_INDEPENDENT_REVIEW | Independent review |
| Open; checks and review pass | READY_FOR_HUMAN_MERGE | Human gate and final SHA recheck |
| Superseded branch still open | SUPERSEDED_OPEN | Human-confirmed closure; never merge |
| Unknown failure or policy violation | ESCALATE / BLOCK | Preserve evidence and request human action |

## Algorithms and rationale

- **SHA binding:** exact equality between current PR head and every accepted check head prevents stale green results from being reused after a commit.
- **Evidence precedence:** identity validation → merge consistency → supersession/closure → exact-head checks → independent review → human merge. Earlier safety gates dominate later success signals.
- **Check aggregation:** require every branch-protection check name to be present on the exact head. Any pending check blocks completion. Any completed check with a conclusion other than success blocks all-green status. Skipped, cancelled, timed-out, neutral, and action-required are not success.
- **Failure diagnosis:** deterministic log signatures first; model-generated hypotheses second. A cause is selected only when logs and reproducible tests support it.
- **Patch minimization:** path allowlists and explicit diff budgets; protected credential, CI/deployment, and metadata paths remain blocked unless trusted policy separately authorizes them.
- **Retry policy:** retry transient/infrastructure failures only after classifying the job. Do not retry deterministic test/lint failures without a repair. Every rerun receives a new run ID and must target current head.
- **Acceptance:** exact-head checks + distinct independent reviewer + valid provenance. Merge state alone is not acceptance.
- **Audit integrity:** canonical JSON and SHA-256 report digest; durable append-only journal. Hash chaining detects mutation but is not a trusted timestamp, signer identity, or external tamper-proof anchor.

## Implementation and tests

- src/imia/pr_repair_campaign.py: PR catalog, typed observations, identity validation, deterministic decision engine and failure classifier, read-only campaign runner, hash-bound report.
- tests/test_pr_repair_campaign.py: exact scope, stale evidence, pending/failing checks, merge evidence gaps, independent review, supersession, closure, malformed check results, duplicate check names across jobs, and deterministic report hashing.

Run:

    python -m pytest tests/test_pr_repair_campaign.py
    ruff check src/imia/pr_repair_campaign.py tests/test_pr_repair_campaign.py

## Success criteria

1. All 11 PRs observed from GitHub with current lifecycle and exact head/base metadata.
2. Stale check-runs never count toward success.
3. Every failed job has a log reference/digest and a diagnosed or escalated cause.
4. No patch runs without host authorization and isolated execution receipts.
5. Targeted, module, integration, full-suite, static-analysis, and required CI checks pass on final head.
6. A distinct independent reviewer approves the exact patch and head.
7. Merge occurs only through a separate human gate; post-merge mainline state is verified.
8. Every decision and transition is journaled and reproducible.
9. No unsupported mathematical or scientific acceptance claims.

A successful campaign report may still contain unresolved evidence gaps or superseded PRs. Those are explicit non-success states, not something the agent should hide.
