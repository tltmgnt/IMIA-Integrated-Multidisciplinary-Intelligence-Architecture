# M51 — Governed research scheduling
This is a prototype stacked on M50 (PR #336), not a proof engine. The controller schedules explicitly enqueued candidates within per-session step and estimated-unit budgets. It checkpoints queue state and records callback results. The caller supplies evaluation and evidence references; references are not independently verified. Scores are heuristic, not scientific evidence. The controller does not generate hypotheses, execute experiments, verify proofs, enforce wall-clock limits, or authorize real resource consumption. Callback code must be trusted and separately sandboxed and budgeted by the host.

Run: python -m unittest discover -s tests -p 'test_m51_governed_research.py'

A supported result is not a theorem proof. No result can be promoted to proven by this controller. Future work: integrate the M50 dossiers, add independent verification and provenance validation, implement adaptive candidate generation and resource authorization, and test crash-safe persistence. Checkpoints are JSON strings; the caller is responsible for durable storage and integrity. No claim of independent reproduction or solution to a Millennium Problem is made.
