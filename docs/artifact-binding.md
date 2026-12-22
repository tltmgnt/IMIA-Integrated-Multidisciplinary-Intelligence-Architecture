# Milestone 121: mathematical artifact binding

ArtifactBundle carries source, candidate, theorem and result bytes, a declared
formal representation and an execution statement. assess_artifacts compares
the source against the current obligation digest and checks the remaining
artifact digests against the execution record, including declared assumption
closure and outcome. assess_artifact_graph applies this to every reachable
obligation and combines the results with whole-proof semantic review readiness.
Missing or inconsistent bundles block review readiness. Extra bundles are ignored.

## Trust boundary

This is a consistency check, not authentication or proof verification. The
caller must establish artifact origin, authenticate execution evidence, and
independently establish that the theorem bytes encode the reviewed formal
statement and that the recorded run actually checked the candidate against it.
The caller must supply an appropriate trusted-assumption policy. A matching
hash alone does not establish any of those facts. No obligation is promoted;
proof validity remains NOT_ASSESSED.

## Tests

Run `pytest tests/test_artifact_binding.py` and the full test suite.
Tests cover byte substitution, missing transitive bundles, mismatched
obligation identity, untrusted assumptions, and preservation of review state.
