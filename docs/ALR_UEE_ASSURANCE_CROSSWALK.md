# ALR Evidence Verifier — UEE Six-Dimension Assurance Crosswalk

This crosswalk applies the six-dimension assurance model used by Universal Eventuality Engineering to the bounded IMIA-ALR evidence-verification component. It is an implementation crosswalk, not adoption of a canonical E001–E160 taxonomy. No eventuality IDs or definitions are invented here.

| Dimension | ALR obligation | Implemented control | Required evidence |
|---|---|---|---|
| Detection | Detect malformed, altered, missing, or inconsistent evidence | Schema/field checks, digest recomputation, replay and ledger checks | Rust negative tests; tamper rejection |
| Classification | Distinguish supported synthetic records from unsupported modes and states | Schema version, simulation/synthetic markers, status and gate validation | Valid synthetic fixture; physical-mode and claim-promotion rejection |
| Handling | Fail closed when an obligation is unmet | CLI emits a rejection verdict and exits nonzero | CLI integration tests for invalid evidence |
| Persistence | Preserve a reproducible reference to the assessed artifact and source state | Bundle digest, replay digests, event hash chain; durable storage remains host responsibility | Exact source commit, artifact digest, CI run |
| Governance | Prevent software verification from promoting scientific claims | No-claim-promotion invariant and human-review-only eligibility | Unit test and documented authority boundary |
| Verification | Independently check producer output | Separately implemented Rust verifier and Python-to-Rust interoperability | Shared golden serialization vector and end-to-end fixture |

## Status semantics

- A passing test establishes only the tested software invariant.
- A mapped control is not a verified control.
- Missing, malformed, or inconclusive evidence is not PASS.
- The Rust implementation is a separate implementation of the Python bundle contract, but both share the same schema and assumptions; common-mode defects remain possible.
- A passing software verifier does not authenticate source identity, prove scientific truth, establish novelty, or reproduce a physical experiment.

## Current coverage accounting

This PR implements the verifier controls in the table above. It does not claim that every possible ALR eventuality has been identified or assessed. A future taxonomy registry must be versioned and reviewed before assigning canonical eventuality identifiers. Dimension-level coverage must remain explicit; do not collapse the six dimensions into a single score that can hide a critical gap.