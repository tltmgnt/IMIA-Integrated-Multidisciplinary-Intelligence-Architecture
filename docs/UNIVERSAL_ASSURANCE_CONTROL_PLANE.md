# IMIA Ω∞ Universal Assurance Control Plane

**Status:** Initial reusable implementation; adoption and enforcement are repository-by-repository.

## Purpose

PR #970 established cumulative curriculum instructions and provenance intake. This control plane adds a reusable GitHub Actions workflow and a versioned, tool-neutral result contract so repositories can invoke a common baseline while retaining their own domain-specific checks.

The canonical implementation is:

- `.github/workflows/universal-assurance.yml`
- `schemas/universal-assurance-result.schema.json`
- `.github/workflows/universal-assurance-selftest.yml`

## Operating model

1. A consuming repository calls the reusable workflow from this repository.
2. The workflow checks out the caller's exact `github.sha`.
3. It discovers supported manifests (Cargo, Python, Node, Lean, and Go).
4. It runs the corresponding baseline adapter jobs.
5. It aggregates job outcomes without converting a failed job into a pass.
6. It emits `result.json` and a SHA-256 digest as a run artifact.
7. The result is bound to repository, commit, ref, workflow run, and attempt.

The final gate is a required caller-visible check when the consuming repository configures branch protection or a ruleset to require it.

## Supported baseline adapters

| Profile | Detection | Baseline |
|---|---|---|
| Rust | `Cargo.toml` | Clippy and workspace tests on every applicable run; `cargo fmt --check` when Rust source or Cargo manifests change (and on push runs) |
| Python | `pyproject.toml`, `setup.py`, or `requirements.txt` | bytecode compilation; pytest when tests directory exists |
| Node | `package.json` plus lockfile | reproducible npm install and declared lint/typecheck/test/build scripts |
| Lean | `lean-toolchain` plus Lake configuration | Lean action/Lake build |
| Go | `go.mod` | `go test ./...` |

For pull requests, the Rust formatting gate runs when Rust source files or Cargo manifests change; Clippy and tests still run for every detected Rust profile. Push runs perform the full formatting check. This avoids attributing unrelated pre-existing formatting debt to a documentation-only change without weakening checks on Rust changes.

The initial implementation is intentionally conservative. Python project-specific dependencies beyond `requirements.txt`, non-npm Node package managers, monorepo subproject layouts, specialized security scanners, adversarial suites, benchmarks, and scientific reproduction require explicit repository adapters. Their absence must not be described as having passed.

## Result semantics

- `PASS`: the named automated job completed successfully for the recorded commit.
- `FAIL`: an applicable job failed or repository discovery failed.
- `INCONCLUSIVE`: required evidence was unavailable or could not be evaluated.
- `NOT_APPLICABLE`: the adapter did not apply to the detected repository profile.

A PASS is scoped to the named job. It does not imply all checks in the repository passed, and it does not prove mathematical correctness, scientific truth, security, or independent reproducibility.

The SHA-256 file supports integrity comparison of the result bytes. It is not a signature, identity proof, or truth claim.

## Consuming repository integration

Add a caller workflow in the consuming repository. Replace the placeholder with the full immutable commit SHA of the reviewed revision that contains the reusable workflow:

```yaml
name: IMIA Universal Assurance

on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  universal-assurance:
    uses: tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/.github/workflows/universal-assurance.yml@FULL_IMMUTABLE_COMMIT_SHA
    with:
      assurance_profile: auto
      evidence_retention_days: 30
```

Pinning to a full commit SHA prevents an upstream branch change from silently changing the workflow used by a consumer. Update the pin only through a reviewed dependency update.

For a repository that needs a forced profile, use `rust`, `python`, `node`, `lean`, `go`, or `multi-language`. The `auto` profile is recommended for mixed repositories.

## Required-check enforcement

After the caller workflow has run on the default branch:

1. Identify the exact check name reported by GitHub for the caller's `universal-assurance` job.
2. Add that check as a required status check in the repository ruleset or branch protection.
3. Preserve existing required checks; do not replace them with this aggregate.
4. Apply the ruleset to every protected branch that should be governed.
5. Test a deliberately failing fixture in a disposable repository before broad rollout.

A reusable workflow does not automatically install itself in other repositories. Each repository needs a caller workflow, permissions to access the central workflow, and its own required-check policy.

## Security boundaries

- The reusable workflow requests read-only repository contents.
- It does not receive secrets, write repository contents, approve or merge pull requests, or promote claims.
- Third-party actions should be pinned to reviewed full commit SHAs before use in high-assurance production environments.
- Repositories with private visibility or different organizations must verify reusable-workflow access policy.
- Organization-level rulesets and required checks require separate administrative configuration.

## Extension contract

Add specialist adapters for security, formal proof audits, adversarial testing, performance, scientific experiment reproduction, and domain-specific checks. Each adapter must publish its own scope and outcome; the aggregate must preserve every failure and every missing required result.

The shared result schema is the interoperability boundary. Do not collapse test success, proof acceptance, evidence quality, independent reproduction, and human governance into one undifferentiated PASS.

## Rollout acceptance criteria

- [ ] Reusable workflow parses and runs in the source repository.
- [ ] Rust, Python, Node, Lean, and Go adapter fixtures are exercised.
- [ ] Python test extras declared by the repository are installed before collection.
- [ ] Rust formatting is checked on Rust-source/manifest changes without making unrelated documentation-only PRs fail on pre-existing formatting debt.
- [ ] Missing adapter and failed adapter behavior is tested.
- [ ] Result JSON validates against the published schema.
- [ ] Exact commit identity and run provenance are present.
- [ ] Artifact digest is reproducible.
- [ ] At least three consuming repositories integrate the pinned caller.
- [ ] Each consumer preserves its existing specialized checks.
- [ ] Required-check enforcement is separately verified.
- [ ] Cross-repository curriculum ingestion is implemented and reviewed before lessons are treated as shared knowledge.

## Current limitations

This first implementation is a reusable baseline, not a complete organization-wide deployment. It validates its generated JSON result against the published schema and retains a run artifact, but it does not yet automatically ingest arbitrary workflow runs from every repository, discover every custom check, or synchronize curriculum lessons across repositories. Exact process exit codes and detailed toolchain versions remain available in the linked job logs rather than being inferred from the aggregate job conclusion. Those are explicit follow-on work items.
