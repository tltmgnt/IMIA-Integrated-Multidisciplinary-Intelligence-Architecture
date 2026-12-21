# Reproducible Computational Experiments

## Scope

IMIA 2.5 adds versioned experiment records for the existing bounded integer
workflow. A record preserves the declared problem, execution budget, software
version, caller-supplied environment metadata, run artifact, and deterministic
digests. The replay operation validates the retained digests and event chain,
then re-executes the same problem with the retained execution budget.

## API

```python
from imia.experiment import create_experiment_record, replay_experiment

record = create_experiment_record(
    problem,
    max_states=100_000,
    software_version="0.1.0",
    environment={"python": "3.11", "platform": "linux"},
)
result = replay_experiment(record)
assert result["valid"] and result["reproduced"]
```

Environment metadata is supplied by the caller; IMIA does not silently collect
host identifiers or other machine information. Metadata must be JSON-compatible.

## Validation behavior

Replay checks:
- Experiment-record and retained run-artifact digests.
- The hash-linked audit event sequence and final head digest.
- The problem digest and deterministic result projection.
- Re-execution using the recorded engine and state budget.

The result distinguishes record validity from reproducibility. A valid record
whose replay differs is not reported as reproduced.

## Boundaries

- Replay is limited to the repository's bounded integer workflow. It does not
  execute arbitrary code, rerun laboratory procedures, or reproduce external
  services, stochastic models, or hardware-dependent experiments.
- A hash detects changes only relative to a retained trusted digest. This
  implementation does not sign records, authenticate authors, or prevent an
  attacker from rewriting the record and recomputing every digest.
- Software version and environment fields are caller-supplied declarations,
  not independently attested runtime facts.
- Reproducing a computation does not validate the scientific model, data,
  assumptions, or interpretation. Human and domain review remain required.
