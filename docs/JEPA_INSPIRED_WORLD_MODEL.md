# JEPA-inspired latent world-model baseline

## Implementation status

IMIA now includes a small trainable, dependency-free linear latent predictor. It is intentionally called JEPA-inspired, not JEPA: it is not Yann LeCun's implementation and has no perceptual backbone, hierarchical nonlinear representations, masking objective, large-scale pretraining, or physical grounding.

## Model

For observation x_t, action a_t and next observation x_(t+1):

- z_t = f_theta(x_t), an online linear encoder.
- z_target_(t+1) = f_xi(x_(t+1)), a target encoder.
- z_hat_(t+1) = g_phi([z_t, a_t]), an action-conditioned predictor.
- L = mean((z_hat_(t+1) - z_target_(t+1))^2).

The target encoder is updated only by exponential moving average (EMA) of the online encoder. It receives no gradient update. The implementation uses explicit SGD for a transparent, small reference baseline.

## Usage

```python
from imia.jepa_world_model import LinearJEPAWorldModel

train = [
    {"observation": [0.2, 0.1], "action": [1.0], "next_observation": [0.3, 0.2]},
    {"observation": [0.3, 0.2], "action": [0.0], "next_observation": [0.3, 0.2]},
]
held_out = [
    {"observation": [0.4, 0.1], "action": [1.0], "next_observation": [0.5, 0.2]}
]

model = LinearJEPAWorldModel(observation_dim=2, action_dim=1, latent_dim=4, seed=7)
training_report = model.train(train, epochs=200, learning_rate=0.001, ema_decay=0.99)
held_out_report = model.evaluate(held_out)
ablation_report = model.action_ablation(held_out)
artifact_digest = model.model_sha256()
```

The held-out samples must be frozen and excluded from training. The API cannot independently verify dataset provenance or prevent caller-side leakage; production workflows must bind split manifests and dataset digests.

## Metrics and limits

- Training latent MSE is a diagnostic, not generalization evidence.
- Held-out latent MSE and cosine similarity compare predicted and target latent representations, not raw physical-state accuracy.
- Action ablation measures predictive contribution, not causal effect.
- The model digest fingerprints its serialized parameter state; it does not authenticate provenance or authorship.
- No planner, perception stack, nonlinear function approximator, uncertainty estimator, safety controller, or causal identification engine is included.

## Reproduction

Run:

```bash
pytest tests/test_jepa_world_model.py
pytest tests/test_world_model_challenge.py
```

Run the complete repository suite and lint before merge. Report model/dataset/protocol digests, frozen split manifests, all failures, baselines and ablations. Do not call the system scientifically validated from unit tests alone.
