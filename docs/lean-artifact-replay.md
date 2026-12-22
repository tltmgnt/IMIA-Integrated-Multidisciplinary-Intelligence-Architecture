# Milestone 110: artifact replay

Replay recomputes the manifest and artifact hashes and checks expected source,
project and toolchain identities and successful exit status. Expected digests
must come from a trusted independent source, not the capture being checked.
A matching digest establishes integrity relative to that expectation only.
It does not authenticate a producer, verify the actual installed environment,
establish dependency completeness, or establish proof validity.

Tests use a Python subprocess stand-in. Integration with authenticated
execution statements, dependency registry binding and real Lean is pending.
