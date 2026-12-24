# W3.23 — Sandboxed Execution and Resource Governance

## Implemented controls

- Worker launched with an argument vector, no shell, isolated Python mode,
  closed inherited file descriptors, and a new process session.
- Child receives a minimal environment allowlist rather than the full parent
  environment.
- Child runs with a temporary working directory that is removed after exit.
- POSIX worker applies hard/soft limits for CPU time, virtual address space,
  output file size, and open file descriptors before importing the solver.
- Core dumps are disabled where the platform exposes RLIMIT_CORE.
- Parent enforces a wall-clock timeout and retains stdout/stderr, exit code,
  and stream digests.
- Resource policy is explicit in the execution record and worker provenance.

## Security boundary

This is constrained same-host execution, not a complete OS sandbox. The worker
still runs with the invoking user's OS identity and may access absolute paths
and network resources permitted to that identity. A temporary current directory
does not provide filesystem isolation. The environment allowlist reduces
inherited configuration but is not a security boundary. POSIX resource limits
are unavailable on Windows; this implementation fails closed there rather
than silently claiming equivalent enforcement.

Resource limits apply after the Python interpreter has started, but before the
solver module is imported and executed. They do not constrain interpreter
startup. The worker is intended only for the fixed bounded solver, not arbitrary
untrusted Python code. A dedicated container/VM, seccomp/AppArmor/SELinux policy,
network namespace, UID/GID separation, and external watchdog remain future work.

## Epistemic and governance boundary

A successful bounded run remains computational evidence for the declared
problem. It does not establish cross-host independence, empirical replication,
or scientific truth. TECT human review remains mandatory. No knowledge promotion
or policy activation occurs.

## Tests

Regression tests cover a successful resource-limited worker, applied-limit
reporting, invalid memory/CPU limits, timeout, problem mismatch, and nonzero
worker exit. Test and CI status must be reported from actual commit checks.
