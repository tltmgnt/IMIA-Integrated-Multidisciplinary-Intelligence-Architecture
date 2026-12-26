# Reusable Rust + Lean CI workflow template

This repository provides a reusable GitHub Actions workflow for projects that combine
Rust implementation code with Lean formalization.

## Workflow

- Template: `.github/workflows/reusable-rust-lean-assurance.yml`
- Trigger: `workflow_call` (called by a repository-specific workflow).
- Rust job: checks formatting and runs all Cargo targets for the selected manifest.
- Lean job: reads the repository's committed `lean-toolchain`, installs elan with
  bounded retries for transient network failures, runs `lake update`, and builds the
  selected Lake target.
- Jobs are separate so a failure in one language layer is visible and attributable.

## Example caller

Create `.github/workflows/assurance.yml` in the consuming repository:

```yaml
name: Assurance CI

on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  formal-and-runtime:
    uses: ./.github/workflows/reusable-rust-lean-assurance.yml
    with:
      run_rust: true
      rust_manifest_path: rust/eire_omega/Cargo.toml
      run_lean: true
      lean_working_directory: formal/lean
      lean_target: IMIA
```

Adjust the paths and target to match the consuming repository. If the project has no Rust
or Lean component, set the corresponding `run_rust` or `run_lean` input to `false`.

## Required repository layout

For the default inputs, the repository must contain:

- `rust/eire_omega/Cargo.toml`
- `formal/lean/lean-toolchain`
- `formal/lean/lakefile.lean` or `formal/lean/lakefile.toml`

The Lean toolchain version is controlled by the committed `lean-toolchain` file. Do not
silently substitute a floating Lean version in CI.

## Assurance interpretation

A green Rust job establishes that the configured formatting and test commands passed for
the checked-out revision. A green Lean job establishes that the selected Lean target built
under the pinned toolchain. Neither result alone establishes scientific validity, correctness
of unformalized behavior, completeness of specifications, or correctness of theorem
statements beyond what they encode.

Keep evidence layers distinct:

1. Rust tests: tested runtime and contract properties.
2. Lean build: formal source compilation and elaboration for the selected target.
3. Theorem review: human review of definitions, assumptions, theorem statements, and proof
   dependencies.
4. Independent validation: external reproduction, adversarial tests, or separate proof review
   where the risk warrants it.

The retry policy addresses transient installer/network errors; it must not be used to hide
compiler errors or repeatedly retry deterministic build failures.
