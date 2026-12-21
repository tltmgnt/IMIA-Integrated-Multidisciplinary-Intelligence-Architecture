# IMIA 1.2: explicit review gate

The review gate converts agent proposals into claim records. Without an explicit review, claims remain proposed. A positive review requires a named reviewer, rationale, and nonempty registered evidence references also cited by the proposal. Negative reviews record rejection. Incomplete runs cannot be reviewed.

```python
from imia.agent_runtime import MockProvider, run_research
from imia.review_gate import evaluate_run
run = run_research(MockProvider(), "Which observations are missing?")
print(evaluate_run(run, set()).to_json())
```

For a reviewed proposal, supply a ReviewDecision to evaluate_run. Reviews are caller-supplied; the system does not authenticate reviewers, inspect source content, or establish scientific truth. A supported status records the supplied review, not independent verification. Reproduction is not granted by this gate. Claim IDs are local to a run; persistence and cross-run identity are future work.

Run pytest to check the reference tests. No live model or external service is required. The gate is not a substitute for domain review, independent replication, or production authorization.
