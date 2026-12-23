# W3.22 — Process-Isolated Execution and Reproduction

## Capability

W3.22 executes the W3.21 recursive bounded-integer backend in a child Python
process using an argument vector (no shell) and JSON over standard input/output.
The parent applies a timeout, captures the exit code and output streams, hashes
the request/stdout/stderr, validates the worker result schema and result digest,
and compares the result digest with the retained primary experiment.

Outcomes distinguish completed matches, divergence, timeout, nonzero exit,
invalid output, invalid result digest, and incomparable problem identity.
Failures are retained as evidence and are never converted into successful
reproduction.

## Evidence and provenance

The record retains execution ID, request digest, executable/runtime/platform
declarations, command, process boundary, return code, stdout/stderr and their
SHA-256 digests, worker-reported process ID/runtime, result digest, and comparison
status. These values support audit and replay investigation; they are not
cryptographic attestation. The worker-reported fields are self-reported by code
running on the same host.

## Assurance boundaries

- A child process is a process/fault boundary on the same host, not a separate
  machine, organization, or trust domain.
- The environment and executable are not sandboxed or hardware-attested.
- Output digests detect later byte changes only when the expected digest is
  independently retained; they do not authenticate the producer.
- A matching digest establishes matching encoded computational output for the
  declared finite problem, not empirical replication or scientific truth.
- Human TECT review remains mandatory. No knowledge promotion or policy
  activation occurs.
- The worker executes only the bounded integer backend; this is not arbitrary
  user-code execution.

## Validation scope

Regression tests cover successful child execution, problem identity mismatch,
timeout handling, nonzero exit, malformed JSON, budget failure, and invalid
timeout configuration. Test execution/CI status must be reported from the
actual commit's GitHub checks; authored tests are not evidence of passing tests.
