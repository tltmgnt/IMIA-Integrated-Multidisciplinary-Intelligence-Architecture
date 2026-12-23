# M51 — Integrated assurance

The M50 fixed fixture is executed with Lean in a dedicated CI job. The job
captures Lean and Lake version output, project-file hashes and a JSON report.
The report gate checks integrity and basic completeness; it never promotes a
claim. The CI job requires baseline success and a failed removal variant, but
failure diagnostics must be reviewed to establish the cause.

## Limits
Imported artifact hashes are not collected. A report hash is not an
attestation. The job is not independent reproduction. M48 extraction and M49
reconciliation are not integrated yet. A failed variant does not establish
logical necessity. The runner uses a trusted local toolchain and is not sandboxed.

## Acceptance
Run the CI job, inspect its report and diagnostics, independently reproduce
the results, capture imported artifacts, and integrate M48/M49 before accepting
the full assurance pipeline. Python gate tests are authored separately.
