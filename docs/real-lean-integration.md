# Real Lean replay integration

Run the opt-in integration tests with Lean 4.37.1 on PATH:

    IMIA_REAL_LEAN=1 python -m unittest discover -s tests -p test_real_lean_replay.py -v

The dedicated CI job installs the pinned toolchain and requires Lean to be
available. Ordinary test runs skip these tests unless explicitly enabled.
Tests cover a valid replay, an invalid proof, sorryAx rejection and altered
candidate identity. They use small trusted local examples only.

This is not a sandbox, an independent attestation service or a proof of
mathematical truth. The toolchain and source must be trusted. The tests do
not yet exercise the full multi-obligation graph with real Lean. CI results
must be checked before claiming successful execution.
