# Scientific Observations and Evidence Traceability

## Typed observations

`ObservationRecord` captures an observation ID, subject ID, measured property,
numeric `Quantity`, timezone-aware timestamp, method, evidence references,
optional standard uncertainty, conditions, and metadata.

The current uncertainty field is a non-negative standard-uncertainty magnitude
in an explicitly declared compatible unit. It is not a complete uncertainty
budget and is not propagated through calculations.

## Referential integrity

`validate_traceability(evidence_records, observations, claims, known_subject_ids)`
checks:
- Unique evidence and observation identifiers.
- Basic evidence-record validity.
- Observation field, timestamp, quantity, and uncertainty validity.
- Observation-to-evidence references.
- Claim-to-evidence references.
- Optional observation subject membership in a supplied subject-ID catalog.

A valid result means the recorded references and implemented structural checks
are consistent. It does not mean the evidence is authentic, relevant,
independent, sufficient, or scientifically conclusive.

## Example

```python
from imia.evidence import EvidenceRecord
from imia.observations import ObservationRecord
from imia.traceability import validate_traceability
from imia.units import Quantity

evidence = EvidenceRecord(
    evidence_id="E-1",
    source_id="lab-notebook:42",
    locator="page/3",
    evidence_type="measurement",
    collected_at="2026-12-18T10:00:00Z",
    method="instrument export",
)
observation = ObservationRecord(
    observation_id="O-1",
    subject_id="sample-1",
    property_name="length",
    value=Quantity(2.0, "m"),
    observed_at="2026-12-18T10:00:00Z",
    method="caliper",
    evidence_refs=["E-1"],
    standard_uncertainty=0.01,
    uncertainty_unit="m",
)
result = validate_traceability(
    [evidence], [observation], known_subject_ids={"sample-1"}
)
print(result.to_dict())
```

## Boundaries and next work

This release checks references, not evidential support. Future work should add
typed calibration records, uncertainty budgets and propagation, source
authentication, controlled vocabularies, and domain-specific evidence review.


## Calibration and uncertainty integration

An observation may optionally declare calibration_id and attach an UncertaintyBudget. The budget is validated and its output unit must be dimensionally compatible with the observed quantity.

When validate_traceability receives calibration records, it resolves each observation's calibration reference and checks that the observation timestamp falls within the calibration interval (inclusive). Missing calibration links and out-of-interval calibrations fail validation. Calibration records continue to be checked against their own evidence references.

This linkage is structural: it does not prove that the instrument used the declared calibration, that calibration evidence is authentic, or that the budget includes every relevant uncertainty source. A calibration's standard uncertainty is not silently added to an observation budget; users must include it explicitly as a named component when appropriate.
