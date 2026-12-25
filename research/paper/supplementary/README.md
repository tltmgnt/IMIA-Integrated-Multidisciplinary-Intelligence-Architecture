# Supplementary materials

This directory is the release checklist and planned layout for a submission's supplementary package. Do not label it complete until the artifacts exist, are reviewed, and are frozen against a release commit.

## Required package layout

~~~text
supplementary/
  README.md
  preregistration.yaml
  source/
    release-commit.txt
    dependency-lock.txt
    build-and-run.sh
  tasks/
    task-catalog.json
    task-data/
    answer-keys/
  raw/
    participant-anonymized/
    execution-logs/
    tool-outputs/
  verification/
    seeded-defects.json
    expected-detections.json
    independent-reproduction/
    formal-checks/
  analysis/
    analysis-plan.md
    scripts/
    results/
    figures/
  manifests/
    SHA256SUMS
    artifact-manifest.json
  reports/
    deviations.md
    limitations.md
    reviewer-rubric.md
~~~

## Artifact requirements

### A. Source and environment
- Exact release commit and tag.
- Python version and platform.
- Full dependency lock, not only broad version ranges.
- Installation and execution commands.
- CI run identifiers and job outcomes for the release commit.

### B. Inputs and tasks
- Exact task definitions and immutable IDs.
- Dataset/source locators, versions, licenses, and transformations.
- Randomization and seed policy.
- Separate answer keys for controlled evaluation.

### C. Execution records
- Raw stdout/stderr and structured outputs.
- Experiment records and replay outcomes.
- Resource usage and timeout/cancellation records where relevant.
- Clear distinction between repository-native outputs and exploratory external calculations.

### D. Verification
- Independent checker source and version.
- Seeded defect definitions and expected detection labels.
- Formal theorem source, assumptions, imported modules, toolchain, and kernel-check logs.
- Independent reproduction reports.

### E. Analysis
- Frozen analysis plan and scripts.
- Raw and processed data.
- Effect estimates, uncertainty intervals, and all prespecified outcomes.
- Missing-data handling, exclusions, and deviations.

### F. Integrity and release
Generate checksums after all files are final:

~~~bash
find supplementary -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > supplementary/manifests/SHA256SUMS
sha256sum -c supplementary/manifests/SHA256SUMS
~~~

Archive the final package in a versioned release or DOI-backed repository. Keep the checksum manifest and release metadata. A checksum is not a digital signature and does not establish author identity.

## Current status

At package creation, this is a **structure and protocol**, not a completed study supplement. No participant data, independent reproduction results, final environment lock, or empirical evaluation outputs are asserted to exist.
