# Evidence Provenance and Physical Quantities (v0.2 foundation)

## Evidence record

The initial `EvidenceRecord` captures a stable evidence identifier, source identifier, exact locator, evidence type, ISO-8601 collection timestamp, acquisition method, source version, license, transformation history, reviewer, and metadata.

The record's SHA-256 digest fingerprints the serialized record. It does not authenticate the publisher, prove that the source is genuine, or show that the evidence supports a claim. Production deployments should add signed provenance, trusted identity, immutable run manifests, and access controls.

## Quantities

The starter unit registry supports selected SI base and derived units. Conversion is allowed only when dimensional vectors match. Temperature conversion currently covers Kelvin only; offset units such as Celsius and Fahrenheit are deliberately excluded until affine conversions are implemented and tested.

This registry is intentionally small. Domain adapters must declare supported units and reject unsupported or ambiguous values rather than silently guessing.


## Point-cloud uncertainty contract

`imia.point-cloud-uncertainty.v1` records the ordered point-cloud shape and coordinate unit, optional per-point/per-coordinate deterministic absolute-error bounds, calibration state and reference, instrument/localization metadata, sampling design, missingness, dependence, noise-model declaration, and provenance references.

Unknown values are explicit. Missing coordinate bounds remain `null`; they are never replaced with zero. The contract distinguishes `unknown`, `partial`, and `characterized` declaration coverage. “Characterized” means the declared dimensions are populated, not that the measurement process is validated.

Coordinate bounds are worst-case absolute bounds in the declared coordinate unit. They are not standard errors, covariance matrices, probability distributions, or confidence intervals. Sampling and noise declarations are metadata at this stage; no inferential propagation is implied. See `src/imia/point_cloud_uncertainty.py` and `tests/test_point_cloud_uncertainty.py`.
