# WMC six-campaign orchestrator

## Purpose

`imia.wmc_orchestrator.run_wmc_campaigns` is the experiment coordination layer
between the JEPA-inspired latent predictor and the World Model Challenge campaign
registry. It makes implemented scope and missing capabilities explicit.

## Current implementation boundary

| Campaign | Current disposition | Required next scientific capability |
|---|---|---|
| WMC-01 | Executable predictive baseline | Representation quality, baselines, held-out/OOD validation |
| WMC-02 | Executable predictive baseline | Action ablation and domain-grounded consequences |
| WMC-03 | Randomized-trial evaluator (optional input) | Preregistered intervention design, causal assumptions, balance and negative-control review |
| WMC-04 | Blocked | Long-horizon planner, task metrics and safety constraints |
| WMC-05 | Blocked | Sequential tasks, adaptation, retention and forgetting |
| WMC-06 | Blocked | Hypothesis-to-experiment cycle and independent reproduction |

The orchestrator intentionally does not map one predictive experiment onto all six
campaigns. A blocked campaign is a truthful result, not a failed test.

## Dataset contract

For each executable campaign, pass `train`, `validation`, and `test` batches.
Each batch contains PyTorch tensors named `observations`, `actions`, and
`next_observations`. Supply `split_ids` with a unique identifier for every row
in each split. The orchestrator rejects duplicate or overlapping identifiers and
checks tensor dimensions, finite values, and batch lengths.

Split identifiers help detect accidental overlap; they do not prove that the
underlying source records are independent or correctly assigned. Dataset
custody, preregistration and split policy remain external responsibilities.

## Example

```python
from imia.jepa_world_model import WorldModelConfig
from imia.wmc_orchestrator import run_wmc_campaigns

report = run_wmc_campaigns(
    {"WMC-01": campaign_01_data, "WMC-02": campaign_02_data},
    "artifacts/wmc-run",
    config=WorldModelConfig(
        observation_dim=8, action_dim=3, latent_dim=16, hidden_dim=64
    ),
    seeds=(11, 29, 47),
    training_steps=200,
)
print(report["counts"])
```

## Outputs and evidence

Each executable campaign writes a result record, per-seed checkpoint, validation
metrics, held-out test metrics, action-ablation comparison, protocol digest and
dataset-content digest. A top-level results file and SHA-256 manifest are also
written. The digests are integrity fingerprints of the supplied bytes and protocol
description; they are not signatures or authenticated provenance.

The output deliberately sets `researchos_submission_status=NOT_SUBMITTED`.
ResearchOS evidence submission must wait for the independent reproduction and
review requirements in its dossier contract. The orchestrator does not mark
campaigns scientifically validated.

## Acceptance boundary

Training completion means only that the configured optimizer steps ran. Better
held-out latent metrics are predictive evidence within the supplied data regime.
They do not demonstrate causal identification, physical grounding, planning,
continual learning, scientific discovery, safe control, or a solution to any
open mathematical problem.


## WMC-03 randomized intervention input

WMC-03 can be executed separately from the predictive tensor batches by passing
`causal_trials={"WMC-03": {"protocol": protocol, "records": records}}` to
`run_wmc_campaigns`. See [WMC-03 causal benchmark](WMC03_CAUSAL_BENCHMARK.md)
for the required protocol and record fields. The evaluator reports an
intention-to-treat contrast based on randomized assignment; it rejects
observational assignment and incomplete identification declarations. Its
causal interpretation remains conditional on design assumptions and independent
review. WMC-04 through WMC-06 remain blocked.
