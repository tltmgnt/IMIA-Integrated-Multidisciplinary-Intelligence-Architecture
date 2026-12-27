# IMIA three-language assurance architecture

## Purpose
IMIA assigns complementary responsibilities:
- **Python — research and orchestration:** hypothesis exploration, dataset preparation, experiment orchestration, statistical analysis, visualization, and evidence aggregation.
- **Rust — executable implementation and testing:** algorithms, runtime contracts, deterministic transformations, certificate checking, and integrity validation.
- **Lean — formal specification and proof:** mathematical definitions, theorem statements, invariant proofs, and kernel-checked results.

This extends the existing IRRL-Ω gateway and Rust contract crate. It does not create a second proof or claim registry.

## Trust boundaries
| Layer | A passing result establishes | It does not establish |
|---|---|---|
| Python | The recorded analysis job completed under its declared procedure | A universal mathematical theorem |
| Rust | Configured executable tests and contract checks passed | Correctness beyond tested and specified behavior |
| Lean build | The selected target elaborated under the pinned toolchain | That theorem statements model intended claims |
| Lean kernel-checked theorem | Lean's kernel accepted the proof, subject to assumptions and dependencies | Truth of an incorrectly stated or misapplied proposition |
| Correspondence | An explicitly checked implementation/specification relation for the covered boundary | Correctness of unverified code or omitted behavior |

A Rust test pass must never be promoted to a Lean proof. A Lean build is not proof of every repository claim. The theorem statement, assumptions, imported axioms, and interpretation still require review.

## Versioned assurance manifest
The JSON schema is schemas/three-language-assurance.schema.json. It defines
imia.three_language_assurance.v1 and binds evidence to a full source commit.

Claim levels:
- EXPERIMENTAL requires passed Python evidence.
- IMPLEMENTED requires passed Rust evidence.
- FORMALLY_SPECIFIED requires a registered Lean theorem identifier.
- FORMALLY_VERIFIED requires a registered theorem identifier and KERNEL_CHECKED Lean evidence.

The Rust validator enforces internal consistency. It does not authenticate artifacts, run jobs, or independently prove the theorem. Artifact digests must be verified against actual bytes by the ingestion boundary.

## Executable integration
- Rust contract: rust/independent_review/src/assurance_manifest.rs.
- Rust CLI: verify-three-language-assurance.
- Python adapter: src/imia/three_language_assurance.py.
- Lean policy formalization: formal/lean/IMIA/LanguageBoundary.lean.
- Aggregate Lean target: formal/lean/IMIA.lean.
- CI: .github/workflows/three-language-assurance.yml.

Python invokes the Rust verifier and fails closed on missing executable, nonzero exit, or invalid receipt. It has no permissive fallback.

## Separate reproduction outcomes
Build reproduction, experiment reproduction, and mathematical verification remain independent.
A reproducible build does not imply a reproducible experiment. A reproducible experiment does
not imply a theorem. A theorem proof does not imply that an external Rust implementation
realizes the abstract definitions; that requires an explicit correspondence argument or
independently checked certificate.

## P vs NP scope
This architecture is research infrastructure, not a P-vs-NP result. Bounded experiments,
finite-instance checks, implementation tests, or theorems about restricted families must not
be represented as an unrestricted resolution of P vs NP. Claims retain exact quantifiers,
assumptions, model, and scope.
