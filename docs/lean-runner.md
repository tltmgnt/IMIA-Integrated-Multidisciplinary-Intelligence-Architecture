# Lean execution runner

`run_lean(theorem, candidate, executable=...)` writes the exact concatenation
of the theorem prefix, candidate proof and newline to a temporary Lean file,
then invokes the caller-selected executable with a timeout. The theorem prefix
must include the declaration and assignment delimiter. The returned LeanRun
records source, candidate and theorem digests, exit code, output and timeout.
Use `result_bytes()` as the execution result artifact and
`assess_lean_result` to compare it against the exact inputs and recorded bytes.

Example:
```python
from imia.lean_runner import run_lean, assess_lean_result
theorem = b"theorem t : True := "
candidate = b"by trivial"
run = run_lean(theorem, candidate, executable="lean")
errors = assess_lean_result(run, theorem=theorem, candidate=candidate,
                            result=run.result_bytes())
```

## Boundaries
This is a local adapter, not an independent execution service or sandbox.
Use only trusted Lean executables and trusted source. Lean code may execute
arbitrary commands; do not run untrusted candidates in this adapter.
A zero exit code does not establish proof validity: Lean can accept sorry,
axioms and unrelated declarations. The caller must independently verify the
intended theorem, assumption closure, absence of prohibited axioms and
execution provenance. Result consistency does not authenticate the run.
The independent evidence gate in milestone 124 remains separate.

Tests include mocked execution and an optional real Lean smoke test, skipped
when Lean is unavailable. Run `python -m unittest discover -s tests -p
'test_lean_runner.py'` with the package installed.
