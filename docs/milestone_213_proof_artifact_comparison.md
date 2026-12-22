# IMIA Milestone 213 — Proof Artifact Comparison Engine

## Objective

Compare two explicitly supplied proof/reproduction artifact bundles and expose byte-level agreement, disagreement, and missing inputs. The engine must not infer semantic theorem equivalence from hashes, filenames, matching output, or matching kernel-result bytes.

## Implementation

- Validates bundle identity, canonical problem identifier presence, statement version, required artifact SHA-256 digests, execution receipt digest, and optional hardware-attestation receipt digest.
- Compares statement, formal statement, source, project manifest, toolchain, environment, kernel result, proof trace, dependency manifest, and optional research/test/execution artifacts.
- Reports exact byte-identical fields, differing digests, and missing artifacts.
- Separately compares execution receipt and runner-attestation receipt identities.
- Flags problem, statement, formal statement, statement-version, execution receipt, and runner-attestation mismatches.
- Emits a content-addressed comparison report with tamper validation.
- Supports portfolio comparisons only for pairs explicitly supplied by the caller; it does not invent missing dossiers.

## Interpretation rules

- Equal SHA-256 digests indicate byte identity under the supplied digest assumptions, not mathematical equivalence.
- Different digests indicate different bytes, not necessarily different mathematical meaning.
- Equal kernel-result digests do not independently prove the kernel was trusted, the source was intended, or the theorem statement matches the Millennium Problem.
- Semantic equivalence remains `NOT_ASSESSED`.
- Proof validity remains `NOT_VERIFIED`; theorem resolution remains `NOT_ASSESSED`; claim state is not mutated.

## Validation

- 20 synthetic tests authored.
- Tests have not been executed or confirmed passing in this PR.
- No CI pass is claimed.

## Limitations

No theorem parser, Lean AST normalization, elaboration, kernel execution, semantic equivalence checker, artifact store, hardware quote parser, or external reviewer authentication is implemented here. Those are separate trust and formalization boundaries.

## Next milestone

Milestone 214: Independent Disagreement Adjudication — route disagreements to authenticated independent reviewers, preserve dissent, bind decisions to exact artifact digests, and prevent adjudication from automatically promoting proof state.
