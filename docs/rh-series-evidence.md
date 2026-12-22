# Zeta-series evidence replay

The series research module computes exact rational integral-comparison bounds for integer k >= 2. This adapter binds each result to a caller-supplied candidate ID and replays the computation. A SHA-256 digest detects changes to the serialized payload; it does not authenticate the author or establish mathematical truth.

Use make_series_evidence(candidate_id, k, n) and replay_series_evidence(record, expected_candidate_id). Replay rejects mismatched identities and altered digests; matches indicates deterministic recomputation only. The caller must independently establish that the candidate exists and that the calculation is relevant to its statement. No ledger status is changed. This is not a proof of the Riemann Hypothesis, and does not address the critical strip.

Run the repository test suite to check the adapter. Integration with the general candidate ledger and replay registry remains a separate step.
