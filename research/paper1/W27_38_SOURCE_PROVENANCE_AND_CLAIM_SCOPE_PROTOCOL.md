# W27.38 — Source provenance registers and claim-scope protocol

## Purpose

Create an auditable bridge between each machine-readable proof-obligation ledger and the mathematical literature actually relied upon. A citation is not a proof, a bibliography entry is not a verified premise, and a software check is not mathematical reproduction.

## Included artifacts

- `source-provenance.schema.json`: JSON Schema for provenance records.
- Six problem-specific registers under `source-provenance/`.

## Required source-review procedure

1. Retrieve the official problem statement and preserve the exact version, retrieval date, stable URL, and local artifact SHA-256.
2. Retrieve primary sources for each claimed lemma or definition. Prefer original papers or authoritative published sources over summaries.
3. Record complete bibliographic metadata and a stable identifier.
4. Map each source to one exact claim. State the hypotheses, domain, conventions, and quantifiers.
5. State both the conclusion licensed by the source and what it does **not** establish.
6. Record theorem/lemma/page/section locators in the claim text; do not silently strengthen a conditional or special-case result.
7. Have a reviewer check the source passage against the proposed use. Keep retrieval, review, and independent mathematical reproduction as separate statuses.
8. Compute SHA-256 for every locally preserved source artifact. A missing hash means the artifact is not integrity-verified.
9. Update the register status only when all records supporting that status have been reviewed. Never mark a source verified merely because a URL resolves.

## Evidence-state semantics

- `NOT_YET_RETRIEVED`: no source artifact has been retrieved.
- `RETRIEVED_NOT_REVIEWED`: source is present, but claim and hypotheses have not been checked.
- `REVIEWED_CLAIM_SCOPED`: the exact cited claim and its limitations have been reviewed.
- `REJECTED`: source is unsuitable, inaccurate, or does not support the mapped claim.

These states do not mean that the corresponding proof obligation is discharged. A source can establish a known lemma while leaving the target conjecture entirely open.

## Mathematical integrity constraints

- No bounded computation is accepted as proof evidence for an unrestricted statement.
- Finite computations may be retained only as diagnostics and must be labeled accordingly.
- Do not convert a numerical pattern, analogy, heuristic, conditional theorem, or special-case theorem into a universal claim.
- Preserve the distinction between source verification, derivation correctness, formal proof checking, independent reproduction, and expert acceptance.
- Empty metadata and null hashes are intentional placeholders, not verified evidence.

## Current state

All six registers are initialized as `NO_SOURCE_VERIFIED`. This PR establishes a schema and review protocol; it does not claim that any new source has been retrieved, any proof obligation has been discharged, or any Millennium problem has been solved.
