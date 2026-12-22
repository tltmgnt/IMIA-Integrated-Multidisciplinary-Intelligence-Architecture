# Authenticated real Lean graph integration

The opt-in test constructs an obligation graph, semantic reviews, artifact bundles,
correspondence and execution bindings, signed test receipts, and actual Lean
runs. It invokes the full replay gate without mocking graph assessment.

Run with `IMIA_REAL_LEAN=1 python -m unittest discover -s tests -p test_authenticated_real_lean_graph.py -v`.
The pinned real-lean workflow also runs this test.

The fixture checks a reachable dependency, an unreachable obligation, invalid
receipt authentication, missing execution binding and missing reviewed binding.
It verifies that assessment does not promote obligation state.

## Trust boundary

The HMAC key is a public test-only fixture, not production authentication.
The verifier identity and environment are simulated labels; this does not
establish organizational independence or a separate execution environment.
The theorem correspondence and semantic reviews are synthetic reviewer inputs.
The Lean executable and inputs must be trusted; execution is not sandboxed.
Review readiness is not a proof-validity judgment (NOT_ASSESSED).
