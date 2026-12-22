# Real Lean graph replay integration

Run with `IMIA_REAL_LEAN=1 python -m unittest discover -s tests -p test_real_lean_graph.py -v` with the pinned Lean toolchain installed.

The tests exercise the actual integrity and replay gates with real Lean processes for multiple obligations. The upstream prover-evidence graph is a fixture, not a real graph traversal or authenticated evidence pipeline. The fixture specifies which obligations are reachable.

Cases cover successful replay, missing reviewed binding, prohibited sorryAx in a reachable dependency, exclusion of an unreachable obligation, and mismatched reviewed binding. The existing real-lean CI job runs these tests.

This is not a proof-validity judgment: the gate retains NOT_ASSESSED. Lean, the executable environment, and reviewed bindings must be trusted by the caller. Execution is not sandboxed. Full end-to-end graph construction, authenticated evidence and dependency traversal with real Lean remain future work.
