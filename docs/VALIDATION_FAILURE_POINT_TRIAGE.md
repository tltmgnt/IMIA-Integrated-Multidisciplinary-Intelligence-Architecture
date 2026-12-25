# IMIA / ResearchOS — Validation Failure-Point Triage

## Purpose

This module ranks integration and validation blockers from an explicit GitHub PR and
workflow snapshot. It is a deterministic decision aid, not a substitute for inspecting
the actual PR, commit, workflow logs, source changes or mathematical claim.

## Rules

- **P0 — exact-head CI failure:** one or more completed workflows failed on the current
  PR head. Dependent work remains blocked until a new head is validated.
- **P1 — acceptance/integration blocker:** missing or pending exact-head CI, dirty branch,
  moved base branch, duplicate open workstream candidates, changes exceeding an
  explicitly declared scope contract, or a capability not integrated into its target.
- Findings are sorted by priority, category and target. No opaque weighted score is used.
- A successful workflow on a different commit never counts as current-head validation.
- Closed PRs are excluded from the active work queue.

## Repository snapshot assessed

The initial repository inspection found these concrete conditions:

1. PR #489 (older W8.6 candidate) had two exact-head workflow failures. Ruff reported
   I001 import-order violations in cross_domain_evidence_review.py and
   cross_domain_evidence_reproduction.py; the full test suite was skipped.
2. PR #490 (older W8.7 candidate) failed Ruff TRY004 in
   research_assurance_dashboard.py; the full test suite was skipped.
3. PR #492 (older W8.8 candidate) failed Ruff I001 in
   open_ended_research_orchestrator.py; the full test suite was skipped. PR #500,
   another W8.8 candidate, failed the same import-order check.
4. PR #509 (older W8.9 candidate) failed Ruff TRY004 in approval_registry.py;
   focused recovery tests and the full suite were skipped. PR #494 had an
   action_required workflow conclusion, which is not a passing result.
5. PR #498 (W8.6) and PR #501 (W8.7) had successful exact-head push workflows.
   PR #501 also had successful PR-triggered workflows on its observed head.
   This does not make the other branches green.
6. Multiple open PRs claimed W8.6, W8.7 and W8.8 workstreams, including earlier and
   rebased candidates. These are parallel candidates, not independent capability gaps.
7. PR #539 was titled as a single unused-result test fix, but GitHub reported 103 changed
   files, 12,710 additions and 347 deletions. Its base SHA was
   b960fc6eeb62637ea7d96105ced4e79ff5381d5e, while the inspected main head was
   6d20713aa37cf8ca7389e644a378a8e0dbe8887f. No workflow run was found for PR #539's
   observed head.
8. PR #643 was merged into feature/b15-unified-mathematical-assurance-controller,
   not main. The inspected main branch did not contain
   src/imia/research_capability_baseline.py.

The above are point-in-time observations. Re-fetch GitHub state before acting on them;
do not treat this document as a live dashboard.

## Immediate sequencing

1. Stop edits to duplicate W8.6/W8.7/W8.8 candidates; identify one canonical dependency chain.
2. Use the clean W8.8/W8.9 stack as the candidate integration line, but re-check its current
   branch and PR state before accepting it.
3. Fix exact Ruff failures before running expensive suites. A lint failure currently
   prevents downstream tests from executing, so test coverage is unknown for those heads.
4. Rebase/re-scope PR #539 or split it so its diff matches the stated one-test objective.
5. Integrate the B11–B17 mathematical assurance stack into the intended target branch
   through a deliberate dependency-aware PR chain.
6. Run end-to-end mathematical campaigns after the integration tree is stable.

## Acceptance evidence classes

- Software tests establish tested software behavior only.
- Formal proof requires a proof artifact bound to the exact statement, source and
  validated proof checker/toolchain.
- Computational reproduction is a rerun of a computational result; it is not an
  empirical replication.
- Empirical replication requires an independent experiment and retained protocol,
  data, measurements and analysis.
- Human review and provenance attestations are separate gates and must not be inferred
  from a passing test suite.

## Tool contract

evaluate_validation_failure_points(snapshot) consumes the versioned schema and returns
explicit findings. It does not query GitHub, authenticate workflow identities, verify
cryptographic signatures, execute experiments, or establish theorem truth. The caller
must obtain and bind the snapshot to actual repository API responses.
