# M50 — Executable proof assurance

The fixed Lean fixture runs a baseline and a variant with the helper declaration
removed. Each source and result is hashed. This is a local trusted-toolchain
experiment, not a sandbox or independent reproduction.

A failed variant is not proof of logical necessity. A nonzero exit may indicate
a toolchain or other error; review diagnostics before attributing failure.
Timeouts and execution errors are not successful verification. A report digest
is not a signature or proof that the reported execution occurred.

## Acceptance gates
- Run the Python tests and the real Lean fixture in a configured Lake project.
- Capture toolchain, imported artifacts and environment provenance.
- Integrate M48 extraction and M49 reconciliation with the actual fixture.
- Independently reproduce and review results before acceptance.
- Keep scientific claim promotion disabled.
