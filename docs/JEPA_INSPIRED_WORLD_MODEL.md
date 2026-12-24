# JEPA-inspired world-model baseline

## Scope

IMIA now contains an optional trainable latent-prediction baseline. It is inspired by
the Joint Embedding Predictive Architecture (JEPA) family of ideas, but is not a
faithful reproduction of Yann LeCun's complete architecture or research program.

The baseline contains:
- an online observation encoder;
- a stop-gradient target encoder updated by exponential moving average;
- an action-conditioned latent predictor;
- cosine latent-alignment training;
- held-out latent evaluation;
- checkpoint serialization and SHA-256 digest output.

It predicts a future representation, not pixels. It does not establish that the
representation is physically grounded, causally identified, useful for control,
or sufficient for planning.

## Install

```bash
pip install -e ".[world-model]"
```

## Minimal experiment

```python
import torch
from imia.jepa_world_model import JEPAInspiredWorldModel, WorldModelConfig

model = JEPAInspiredWorldModel(
    WorldModelConfig(observation_dim=8, action_dim=3, latent_dim=16)
)
for _ in range(100):
    model.train_step(train_observations, train_actions, train_next_observations)

held_out = model.evaluate(test_observations, test_actions, test_next_observations)
artifact = model.save_checkpoint("artifacts/world-model.pt")
print(held_out, artifact["sha256"])
```

The caller is responsible for frozen train/validation/test partitions and for
ensuring the held-out tensors were not used for gradient updates. The engine does
not load or authenticate datasets. Save the checkpoint digest and protocol/dataset
digests in a ResearchOS dossier.

## WMC mapping

- WMC-01: latent prediction and held-out representation alignment.
- WMC-02: action-conditioned predictor, with action ablation still required.
- WMC-03: not solved; requires interventions and a justified causal design.
- WMC-04: not solved; requires a separately evaluated planner and long-horizon tasks.
- WMC-05: not solved; requires sequential-task retention/adaptation experiments.
- WMC-06: not solved; requires reproducible discovery workflows and independent replication.

## Scientific safeguards

A lower latent loss is an optimization result, not evidence of physical understanding.
Report baselines, action ablations, uncertainty, multiple seeds, OOD performance,
failure cases, and domain-specific outcomes. ResearchOS/TECT must independently
assess evidence before any claim-state transition. No test pass authorizes real-world
action or establishes a scientific breakthrough.


## Action ablation and ResearchOS handoff

The model exposes `action_ablation(observations, actions, next_observations)`, which compares action-conditioned held-out latent MSE with a zero-action baseline. This is predictive ablation, not a causal effect estimate.

After training and evaluating on a frozen held-out split, call `assurance_record(held_out_metrics)` to package the engine schema, training steps, dimensions, and held-out metrics in the optional ResearchOS `model_run` contract. Put the checkpoint SHA-256 from `save_checkpoint()` in the dossier's top-level `model_sha256` field. These are reported metrics; ResearchOS validates structure and numeric ranges but does not recompute model outputs or authenticate dataset partitions.
