# TIC Finding Schema v1

**Implementation:** IMPLEMENTED in this PR.
**Validation:** Unit tests added; CI result pending.
**Scope:** A versioned record envelope for a target-relative TIC computational finding.
**Limitations:** Validation is structural. It does not resolve external references, authenticate sources, validate scientific semantics, or establish truth.

## Required record content

- Finding ID and timezone-aware creation timestamp.
- References to observed and target structures.
- Dataset reference and lowercase SHA-256 digest.
- Observation references.
- Filtration metric, construction and maximum dimension.
- Backend name and version.
- Result payload and its SHA-256 digest.
- Explicit uncertainty state: UNKNOWN, DECLARED, BOUNDED or CALIBRATED.
- Evidence references, interpretation status and provenance metadata.

## Interpretation states

The schema distinguishes MISSING_FROM_MODEL, NOT_YET_OBSERVED, CONTRADICTED_BY_EVIDENCE, HYPOTHESIZED, COMPUTATIONALLY_SUPPORTED, FORMALLY_VERIFIED, EXPERIMENTALLY_SUPPORTED and INDEPENDENTLY_REPLICATED. Higher states are labels that require external governance; the schema does not prove that their evidence is sufficient. Formal verification is only under the encoded proposition and assumptions.

## Integrity and trust boundary

Canonical JSON plus SHA-256 provides deterministic content identity, not authentication, tamper-proof storage or source authenticity. Dataset and output digests must be independently recomputed by consumers. Observation and evidence references are not resolved by this module; W3.2 will bind them to registered records. The output digest covers the result payload, while the finding digest covers the complete envelope.

## Python interface

`TICFinding.validate()` returns deterministic structural errors.
`TICFinding.from_dict()` parses and validates a v1 record.
`TICFinding.digest()` hashes the complete canonical envelope.
`validate_tic_finding()` returns a fail-closed report and explicitly records that external references have not been resolved and scientific truth has not been established.
