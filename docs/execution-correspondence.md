# Milestone 123: execution-to-correspondence integration

ExecutionBinding records the independently expected run, environment,
toolchain, dependency digest and result digest for an obligation.
The graph gate combines these checks with the existing theorem correspondence
and artifact checks for every reachable obligation.

## Trust boundary

Expected bindings and correspondence records are caller-supplied. The caller
must independently establish their authority, authenticate execution evidence,
and establish that the prover actually checked the candidate against the
reviewed theorem. Matching metadata is not proof of execution or mathematical
validity. This gate does not promote obligations; proof validity remains
NOT_ASSESSED.

## Tests

Run `pytest tests/test_execution_correspondence.py` and the full suite.
Tests cover matching bindings, missing and mismatched runs, result and
candidate substitution, and missing transitive execution bindings.
