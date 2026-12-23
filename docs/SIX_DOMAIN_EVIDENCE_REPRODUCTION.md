# M47 — Six-Domain Independent Reproduction & Evidence Registration Ω

## Purpose

M47 connects M46's six bounded computational probes to IMIA's existing
`CampaignEvidenceRegistry` and `ProofRegistry`. It separates primary-output
registration from independent reproduction. A second invocation of the same
engine is not accepted as independent reproduction.

## Workflow

1. Execute a six-domain probe cycle with `run_six_domain_probe_cycle`.
2. Register its evidence with `register_probe_cycle_evidence`.
   - Validates the cycle schema and cycle digest.
   - Requires exactly one dossier for each of the six stable campaign IDs.
   - Requires each dossier to retain effective configuration, engine identity,
     output, and false discovery/solution/theorem flags.
   - Registers one `EvidenceRecord` and one `PROPOSED` claim per campaign.
   - Does not create a reproduced campaign record.
3. Obtain a separately executed reproduction from an independent implementation,
   operator, and environment.
4. Call `register_independent_reproduction` with the independently generated
   output and its provenance identifiers.
   - Requires exact output equality and a matching canonical digest.
   - Registers the campaign in the existing registry only after validation.
   - Leaves the claim `PROPOSED`; computational reproducibility is not proof.

## Example

```python
from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.domain_probes import run_six_domain_probe_cycle
from imia.six_domain_evidence_bridge import (
    register_probe_cycle_evidence,
    register_independent_reproduction,
)

cycle = run_six_domain_probe_cycle("cycle-2026-12-22-a")
registry = CampaignEvidenceRegistry()
registration = register_probe_cycle_evidence(
    cycle, registry,
    implementation_id="primary-commit-sha",
    operator_id="primary-operator",
    environment_id="primary-runtime",
)
# For each campaign, independently implement and execute the same bounded
# computation, then submit that implementation's actual output and identifiers.
```

## Important assurance boundaries

- Identity strings are caller-declared metadata. This package does not
  authenticate operators, source commits, execution environments, or reviewers.
- A digest provides tamper detection for the recorded payload; it does not
  establish truth, correctness, or authenticity.
- The current API validates independent output matching, but does not supply
  six independent implementations. Until those implementations are built and
  executed, all six reproduction states remain `PENDING`.
- Matching output does not automatically change claim status to
  `SUPPORTED` or `REPRODUCED`.
- No formal proof, adversarial review, expert review, or cross-problem discovery
  is fabricated or implied.
- All outputs remain bounded numerical/algebraic probes, not solutions to any
  Millennium Prize Problem.

## Validation

Tests are authored for cycle integrity, six-campaign registration, duplicate
protection, identity separation, reproduction mismatch, and successful
registry registration from a supplied matching independent output. CI must run
before these tests can be described as passing.
