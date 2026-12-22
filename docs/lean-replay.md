# Independent Lean replay

`assess_replay` checks the recorded artifact identities, a caller-supplied
reviewed tuple (theorem name, theorem prefix digest, candidate digest), and
the original axiom audit. It then runs the caller-selected Lean executable
again and requires byte-identical serialized results and a passing audit.

The reviewer must establish that the named declaration actually denotes the
intended theorem. The executable, toolchain, environment and reviewer must
be independently trusted. This is not a sandbox; do not execute untrusted
source or executables. A replay in the same environment is not independent
organizational attestation. Exact output comparison may reject benign
differences. This helper does not automatically integrate into the graph
gate or establish mathematical truth.

Tests use mocked execution; real Lean integration and graph-wide composition
remain to be verified.
