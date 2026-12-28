# E19 — independent DRAT reproduction

**Status:** implementation added; exact-run evidence pending.

## Objective

Reproduce the E17 eight-case reference differential and E18 thirteen-case profile corpus on a newly provisioned GitHub-hosted Ubuntu 24.04 runner, independently of the E18 workflow runner. This tests whether the recorded finite-corpus outcomes reproduce from a clean environment.

## Execution design

Workflow: `.github/workflows/e19-independent-drat-reproduction.yml`

- Runs on a fresh `ubuntu-24.04` hosted runner.
- Checks out an explicit `workflow_dispatch` target when supplied; for `pull_request`, checks out `github.event.pull_request.head.sha` (not GitHub's synthetic merge SHA); otherwise checks out the workflow-trigger SHA.
- Records the event name, PR head SHA, workflow event SHA, and actual checked-out commit separately so the artifact makes the source selection auditable.
- Records target SHA, workflow run/attempt, runner metadata, OS/kernel, compiler, Python, Rust, Cargo, and Git versions.
- Rebuilds the Rust checker and C++17 checker from source.
- Fetches DRAT-trim independently, checks out exact commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`, and builds the reference binary.
- Runs the E17 reference differential and E18 profile-conformance scripts against the rebuilt binaries and pinned reference.
- Requires exactly 8 E17 cases and 13 E18 cases, zero failures, and exact pinned-reference identity.
- Writes JSON summary and SHA-256 manifest, then uploads all evidence even on failure.

Manual replay is supported through `workflow_dispatch` with `target_commit`. Use the exact commit under test; do not substitute a moving branch name in a final assurance record.

## Acceptance criteria

1. Workflow completes on the fresh hosted runner.
2. Target commit in the summary matches the requested immutable commit SHA.
3. E17 reports 8 cases and zero failures.
4. E18 reports 13 cases and zero failures.
5. All E18 verdicts match expected values across pinned DRAT-trim, Rust, and C++17.
6. Reference checkout equals `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`.
7. Artifact contains environment metadata, both full JSON evidence manifests, reproduction summary, and SHA-256 manifest.
8. Artifact and workflow run IDs are recorded in the eventualities matrix.

## Independence boundary

This is an independently provisioned execution environment and a clean rebuild. It reuses the same source corpus and checker implementations; therefore it is an independent reproduction of the finite experiment, not an independent checker implementation, formal proof, or independent review. A second implementation and formal soundness/refinement argument remain separate assurance goals.

No claim about P versus NP follows from E19.
