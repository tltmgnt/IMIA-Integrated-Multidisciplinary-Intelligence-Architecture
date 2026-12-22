# ISVEE Ω — Independent Scientific Validation Engine

This milestone adds a bounded local reproduction pass for IMIA integer optimization artifacts. It uses recursive enumeration and separately written arithmetic, while sharing input validation and the runtime with the original workflow. It is not independent institutional reproduction.

## Workflow
1. Register an artifact in the temporal registry and record review.
2. Check the dependency gate and stale status.
3. Recompute feasibility and optimum under the declared finite bounds.
4. Report LOCAL_REPRODUCTION_PASS, LOCAL_INFEASIBILITY_CONFIRMED, or BLOCKED.
5. Require external reproduction, evidence sufficiency, temporal validity and authorized governance review before scientific validation.

`scientific_validation` remains false. Hashes check internal consistency, not authenticity. This implementation does not authenticate reviewers, certify external evidence, or validate the real-world model. The report refers to the captured registry version, not a guarantee that it remains current. The state budget limits enumeration; shared input validation and runtime are common failure modes.

## Test
Run `python -m unittest discover -s tests -p 'test_isvee.py'` with the package installed or `PYTHONPATH=src`. Tests cover budget rejection, tampering, rehashed incorrect candidates, infeasibility and review gating. CI execution must be checked separately.
