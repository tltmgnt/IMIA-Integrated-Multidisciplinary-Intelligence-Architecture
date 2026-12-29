# IMIA-ALR Ω Parallel Closed-Loop Simulation Layer

This layer implements a deterministic simulation workbench across instrument
simulation, adapter conformance, candidate ranking, bounded closed-loop
execution, anomaly suspension, deterministic replay, and evidence-gated
human-review eligibility.

## Components

- `InstrumentSimulator`: deterministic synthetic readings from explicit,
  caller-supplied model coefficients. Its emergency-stop method only changes
  simulator state.
- `validate_adapter_contract`: reuses the runtime-assurance static contract
  for adapter identity and required methods.
- `rank_candidates`: ranks validated candidate specifications using explicit
  expected-information-gain, discovery-value, cost, and risk inputs.
- Adaptive feedback: an optional `SelectionPolicy.feedback_metric` uses the
  previous synthetic observation and caller-declared candidate model prediction
  to adjust subsequent candidate ranking. This is a transparent heuristic,
  not Bayesian updating or evidence of causal learning.
- `ClosedLoopResearchEngine`: executes a bounded number of simulations,
  checks readings, suspends on anomalies, records guarded state transitions,
  and requests deterministic replay.
- `replay_simulation`: compares a fresh simulator's output with the expected
  result. This is same-code deterministic replay, not independent replication.
- Claim gate: at best returns `ELIGIBLE_FOR_HUMAN_REVIEW`; it never promotes a
  scientific claim.

## Simulation model

Add a `constraints.simulation` object to an otherwise valid experiment:

```json
{
  "parameter_name": "dose",
  "parameters": {"dose": 2.0},
  "models": {
    "response": {"base": 1.0, "slope": 2.0, "noise": 0.0}
  }
}
```

For each declared measurement, the simulator computes
`base + slope * parameter + deterministic_noise`. Noise is bounded by the
configured non-negative amplitude and seeded from the experiment ID,
measurement name, and parameter. No empirical calibration is implied.

To enable feedback-guided selection, set `SelectionPolicy(feedback_metric="response",
feedback_weight=0.25)`. Later candidates receive an additional score proportional
to their model-predicted distance from the most recent simulated observation
for that metric. This encourages exploration of model disagreement; it does not
update hypothesis probabilities or establish discovery.

## Safety and evidence boundaries

- Simulation-only. The engine rejects adapters not declared as simulation.
- No physical device, network endpoint, robot, actuator, or lab is contacted.
- Software suspension is not a physical emergency stop or hardware interlock.
- Caller-supplied model values, selection scores, and limits are assumptions.
- Replay shares the same implementation and is not independent scientific
  reproduction.
- `ELIGIBLE_FOR_HUMAN_REVIEW` is not evidence of truth, validity, novelty, or
  reproducibility in the physical world.
- A future physical integration requires a separately reviewed design,
  institutional authorization, independent safety systems, device-specific
  validation, hardware-in-the-loop tests, and human approval.

## Verification

Run:

```bash
pytest tests/test_alr_closed_loop.py tests/test_alr.py tests/test_alr_assurance.py
```
