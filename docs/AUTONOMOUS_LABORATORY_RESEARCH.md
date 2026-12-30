# IMIA-ALR Ω — Autonomous Laboratory Research

## Initial implementation boundary

IMIA-ALR Ω adds a first software milestone for planning and governing a research
cycle. It is intentionally not represented as a fully autonomous laboratory.
The implementation provides:

1. A portable, validated experiment specification.
2. Competing-hypothesis intake and expected-information-gain ranking using
   IMIA's existing `imia.active_learning` selector.
3. Deterministic simulated execution with explicit synthetic-data labels.
4. A fail-closed authorization contract for externally supplied physical
   laboratory adapters.
5. Hash-digested execution records with integrity validation.

No physical instrument, robot, sample handler, or laboratory network adapter is
included. No device is contacted by this package.

## Quick start

```python
from imia.alr import (
    SimulatedLabAdapter, build_experiment_spec,
    execute_experiment, plan_research_cycle,
)

spec = build_experiment_spec(
    experiment_id="pilot-001",
    title="Response comparison",
    objective="Compare two candidate response models.",
    sample_ids=["sample-001"],
    instruments=["simulated-spectrometer"],
    protocol=[{"step": 1, "action": "equilibrate"}],
    measurements=[{"name": "response", "unit": "arbitrary_unit"}],
)

plan = plan_research_cycle(
    research_question="Which model better predicts the response?",
    hypotheses=[
        {"hypothesis_id": "h1", "prior": 0.5},
        {"hypothesis_id": "h2", "prior": 0.5},
    ],
    experiments=[{
        "specification": spec,
        "likelihoods": {
            "h1": {"positive": 0.9, "negative": 0.1},
            "h2": {"positive": 0.2, "negative": 0.8},
        },
    }],
)
assert plan["execution_status"] == "NOT_EXECUTED"

record = execute_experiment(spec, SimulatedLabAdapter())
assert record["adapter_result"]["synthetic"] is True
```

## Experiment representation

The `imia.alr-experiment/1.0` contract contains experiment identity, research
objective, sample identifiers, required instruments, ordered protocol steps,
measurement names and units, safety review state, hazards, supervision
requirement, risk level, and caller-declared constraints. It is hardware
independent; adapter-specific command schemas remain a future integration.

## Research-cycle selection

The planner ranks caller-supplied experiment likelihood models using expected
entropy reduction minus cost and risk penalties. Priors and likelihoods are
assumptions supplied by the caller. They are not inferred from evidence or
calibrated automatically. A recommendation is not an execution instruction,
safety approval, or scientific finding.

## Execution and authorization boundary

The built-in adapter is simulation-only. Every simulated measurement is
returned with a null value and `NOT_MEASURED_IN_SIMULATION`; the record is
marked synthetic. This prevents simulated output from being mistaken for
laboratory observations.

An external adapter may declare `execution_mode = "physical"`, but execution
is blocked unless the specification has an approved safety review, the risk
level is low or moderate, and a timezone-aware, unexpired
`HumanAuthorization` matches the experiment and the exact
`physical_lab_execution` scope. The authorization object is a software-level
assertion, not cryptographic identity, institutional approval, or proof that
the operator has authority. External hardware adapters must independently
enforce interlocks, calibration, containment, emergency stops, resource limits,
and local institutional procedures. High-risk and prohibited experiments are
blocked by this initial contract.

## Evidence and limitations

Execution records include a digest of the specification and a digest over the
record. Digest validation detects accidental or uncoordinated modification
relative to the retained digest; it does not authenticate an operator or
instrument and does not prevent coordinated rewriting.

This milestone does not implement instrument drivers, robotic sample handling,
real-time feedback control, laboratory scheduling, calibration validation,
measurement uncertainty propagation, causal inference, autonomous claim
promotion, or cross-laboratory reproduction. Those require separate
requirements, threat modeling, hardware-in-the-loop tests, domain review, and
independent reproduction.

## Verification

Run:

```bash
pytest tests/test_alr.py
```

The tests cover specification validation, recommendation-only planning,
synthetic simulation labeling, missing and mismatched authorization,
high-risk blocking, and record tampering. They are software tests, not evidence
of physical laboratory safety or scientific discovery.


## Laboratory integration increment

The first governed integration primitives are documented in
[ALR Laboratory Integration](ALR_LABORATORY_INTEGRATION.md) and implemented in
`imia.alr_laboratory`. They add a versioned digital-twin state model with
explicit transitions and uncertainty propagation, simulation-only instrument
adapter registry, conflict-aware in-memory experiment reservations,
fail-closed software interlock assessment, signed authorization receipt
verification through an injected trusted-key verifier, and measurement
provenance records bound to raw-payload digests and metrology identifiers.

This does not contradict the hardware boundary above: no physical driver is
bundled, and the registry explicitly refuses physical dispatch. Scheduler
reservations and consumed authorization IDs are process-local; they are not
durable production services. Software interlocks do not operate hardware safety
circuits. Provenance digests do not authenticate instruments, calibration
authorities, or raw-data origin. The new layer is a software integration
increment, not a certified autonomous laboratory.
