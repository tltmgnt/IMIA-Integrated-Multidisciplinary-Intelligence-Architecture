# Scientific World-Model and Simulation Engine

## Status and boundary

This is a new, explicit scientific modeling subsystem. It is separate from the optional JEPA-inspired latent predictor and does not claim to extend JEPA's learned representation into physical understanding. The first implementation is an interpretable affine transition engine with caller-declared variables, coefficients, intercepts, and process-noise scales.

The engine implements four capabilities:

1. **Explicit state transitions** — evaluate declared next-state equations from a state and action.
2. **Competing predictive models** — score multiple declared models against the same transition observations using descriptive mean absolute error.
3. **Counterfactual scenario generation** — hold the initial state fixed and compare model-conditional predictions under alternate action assignments.
4. **Uncertainty-aware simulation** — Monte Carlo sampling over supplied models and declared Gaussian process noise, reporting predictive quantiles plus within-model and between-model variance.

## Mathematical contract

For state vector (x_t), action/intervention vector (u_t), and next-state feature (i):

[
x_{t+1,i}=b_i+sum_j A_{ij}x_{t,j}+sum_k B_{ik}u_{t,k}+epsilon_{t,i}
]

The deterministic prediction omits (epsilon). The uncertainty simulator samples one supplied model uniformly per draw and then samples independent Gaussian process noise using the model's declared standard deviations.

A `LinearTransitionModel` declares:
- stable model ID and version;
- exact state and action variable names;
- a coefficient for every output/input pair;
- one intercept per output;
- one non-negative process-noise standard deviation per output.

Input feature sets must match exactly. Values and coefficients must be finite. Models compared or simulated together must share the same state-space schema.

## API

```python
from imia.scientific_world_model import (
    LinearTransitionModel, TransitionObservation,
    evaluate_competing_models, run_counterfactuals, simulate_uncertainty,
)

model = LinearTransitionModel(
    model_id="thermal-v1",
    version="1.0",
    state_variables=("temperature",),
    action_variables=("heater_power",),
    coefficients={"temperature": {"temperature": 1.0, "heater_power": 0.5}},
    intercept={"temperature": 0.0},
    process_noise_std={"temperature": 0.2},
)

next_state = model.predict(
    {"temperature": 20.0}, {"heater_power": 2.0}
)

scenarios = run_counterfactuals(
    model, {"temperature": 20.0},
    {
        "heater_off": {"heater_power": 0.0},
        "heater_on": {"heater_power": 2.0},
    },
)

observations = [
    TransitionObservation(
        "trial-1", {"temperature": 20.0},
        {"heater_power": 2.0}, {"temperature": 21.0},
    )
]
comparison = evaluate_competing_models([model], observations)
distribution = simulate_uncertainty(
    [model], {"temperature": 20.0}, {"heater_power": 2.0},
    samples=2000, seed=17,
)
```

## Interpretation and assurance boundary

- A transition is exact arithmetic for the declared affine function, not evidence that the equation describes nature.
- Model ranking is descriptive prediction error on caller-supplied observations. It does not establish a uniquely true model or statistical significance.
- Counterfactual outputs are model-conditional predictions. They are not observed counterfactuals and do not identify causal effects without a defensible intervention design and assumptions.
- Between-model variance measures disagreement among the supplied models. Within-model variance reflects only declared process-noise scales. The empirical quantiles are conditional predictive summaries, not calibrated confidence intervals.
- The current simulator assumes uniform model selection, independent Gaussian process noise, and fixed coefficients. It does not automatically represent parameter uncertainty, correlated noise, measurement error, missing data, hidden state, nonstationarity, or structural misspecification.
- No output promotes a scientific claim, authorizes a physical action, or establishes safety. TECT/TECT-X review, source provenance, domain validation, independent reproduction, and human authorization remain separate requirements.

## Roadmap

| Milestone | Scope | Status |
|---|---|---|
| SWM-01 | Typed explicit affine state-transition contract | Implemented in this increment; tests required |
| SWM-02 | Competing model evaluation on common observations | Implemented in this increment; tests required |
| SWM-03 | Same-initial-state action counterfactual scenarios | Implemented in this increment; predictions only |
| SWM-04 | Reproducible Monte Carlo process-noise and model-disagreement simulation | Implemented in this increment; conditional assumptions |
| SWM-05 | Parameter posterior/ensemble calibration, correlated noise, observation models | Pending |
| SWM-06 | Nonlinear/ODE/PDE and hybrid discrete-continuous solver adapters | Pending |
| SWM-07 | Data provenance, preregistration, validation/OOD protocols and evidence bundles | Pending |
| SWM-08 | TECT-X evidence adjudication and independent domain reproduction | Pending |

## Verification

Run:

```bash
ruff check src/imia/scientific_world_model.py tests/test_scientific_world_model.py
pytest tests/test_scientific_world_model.py
```

These checks validate software behavior only. They do not validate any scientific model against a real system.
