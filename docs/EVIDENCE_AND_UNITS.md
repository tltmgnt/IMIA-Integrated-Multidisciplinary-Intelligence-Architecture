# Evidence Provenance and Physical Quantities (v0.2 foundation)

## Evidence record

The initial `EvidenceRecord` captures a stable evidence identifier, source identifier, exact locator, evidence type, ISO-8601 collection timestamp, acquisition method, source version, license, transformation history, reviewer, and metadata.

The record's SHA-256 digest fingerprints the serialized record. It does not authenticate the publisher, prove that the source is genuine, or show that the evidence supports a claim. Production deployments should add signed provenance, trusted identity, immutable run manifests, and access controls.

## Quantities

The starter unit registry supports selected SI base and derived units. Conversion is allowed only when dimensional vectors match. Temperature conversion currently covers Kelvin only; offset units such as Celsius and Fahrenheit are deliberately excluded until affine conversions are implemented and tested.

This registry is intentionally small. Domain adapters must declare supported units and reject unsupported or ambiguous values rather than silently guessing.
