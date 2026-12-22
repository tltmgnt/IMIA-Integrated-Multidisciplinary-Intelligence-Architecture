# Investigation priority

Rank reachable obligations using downstream impact times readiness times
estimated value, divided by estimated cost plus a positive epsilon.
Readiness is in [0,1]; value and cost are nonnegative. Estimates are supplied
by the caller, not inferred from evidence. Missing estimates are reported
separately; ties use obligation ID. The target itself has zero downstream
impact, so its score is zero under this initial model.

This is a planning heuristic, not an execution gate or proof judgment.
No obligation state is changed. Proof validity remains NOT_ASSESSED.
The score does not yet model prerequisite completion or uncertainty.

Run: `python -m unittest discover -s tests -p test_investigation_priority.py -v`.
