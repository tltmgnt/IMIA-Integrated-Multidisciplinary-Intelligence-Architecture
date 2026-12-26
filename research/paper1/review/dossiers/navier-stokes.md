# Independent review dossier — Navier–Stokes existence and smoothness

Source locator: pages 1–2, alternatives (A)–(D), conditions (1)–(11)

## Review status

**NOT REVIEWED — work packet only.** No reviewer, decision, signature, or mathematical conclusion is asserted by this dossier.

## Source and version bindings

- Authority: Clay Mathematics Institute.
- Official PDF URL: https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf
- PDF SHA-256 (verified against ingested artifact): `c1b5f27b1a64705cfaf1afceea513db5deedca8a18ca56ab32e7f86445a06d0c`
- PDF byte count: 203736
- PDF page count (source register): 6
- Content-addressed artifact path: `artifacts/millennium/sha256/c1/c1b5f27b1a64705cfaf1afceea513db5deedca8a18ca56ab32e7f86445a06d0c`
- Frozen transcription: `research/paper1/STATEMENT_FREEZE_AND_REVIEW.md`
- Transcription commit to review: `a6445c40d9b0d8e4dc450863cf2e2c2f1ff514e7`
- Campaign ID: `P1-NS`

The PDF hash binds the downloaded source bytes. The Git commit binds the transcription version. Neither hash certifies the accuracy or mathematical validity of the transcription.

## Reviewer declaration — complete before review

- Full name: **[reviewer to supply]**
- Affiliation: **[reviewer to supply]**
- Relevant expertise: **[reviewer to supply]**
- Conflict-of-interest declaration: **[reviewer to supply]**
- Independent of transcription author: **[reviewer to attest]**
- Independent of first-pass auditor: **[reviewer to attest]**

Do not mark either independence field true without the reviewer's explicit attestation and supporting conflict disclosure.

## Required review procedure

1. Obtain and inspect the exact PDF bytes identified above; verify its SHA-256 before review.
2. Open the stated source locator and compare the frozen transcription line-by-line, including displayed equations, footnotes, definitions, and cross-references that constrain the target.
3. Record every mismatch with PDF page, section/equation locator, transcription excerpt, proposed correction, and rationale. Do not silently edit the frozen statement.
4. Explicitly assess quantifiers, hypotheses, domains, normalization conventions, exclusions, alternatives, and equivalence claims.
5. Choose exactly one decision: `ACCEPT` only if every fidelity item is preserved and corrections are empty; otherwise `REQUEST_CORRECTION`.
6. Preserve the signed review report as an immutable evidence artifact. Record its SHA-256, UTC timestamp, and how reviewer identity/signature was verified.
7. Submit a receipt conforming to `research/paper1/review/review-receipt.schema.json`. A maintainer then runs the Rust verifier; the ledger is not manually advanced before verification.

## Review checklist

- [ ] Official source, author, title, page count, and source hash match.
- [ ] Every mathematical statement relevant to the target was compared line-by-line.
- [ ] Quantifiers and logical scope are preserved.
- [ ] All hypotheses and regularity assumptions are preserved.
- [ ] Domain, coefficient field, normalization, and conventions are preserved.
- [ ] Alternatives, exclusions, and permitted solution concepts are preserved.
- [ ] No stronger/weaker or finite/bounded substitute has been introduced.
- [ ] Corrections are itemized; no silent edits were made.
- [ ] Reviewer independence and conflicts are explicitly declared.
- [ ] Signed evidence is retained and its digest independently recomputed.

## Problem-specific review focus

- Compare the PDE, incompressibility condition, viscosity, initial data, and forcing terms exactly.
- Review alternatives (A)–(D) individually; confirm the permitted Euclidean and periodic domains and the existence versus breakdown alternatives.
- Verify all numbered decay, smoothness, divergence-free, forcing, and bounded-energy conditions (4)–(11) in the source.
- Confirm that no solution class, boundary/domain condition, or global-in-time requirement has been weakened or altered.

## Decision record

- Decision: **PENDING**
- Corrections: **[none recorded; reviewer to complete]**
- Review evidence path: **[not supplied]**
- Evidence SHA-256: **[not supplied]**
- Signed at (UTC): **[not supplied]**
- Identity/signature verification method: **[not supplied]**

## Assurance boundary

This dossier supports independent **statement-fidelity review only**. ACCEPT does not prove a theorem, validate a candidate proof, establish independent reproduction, or resolve the Millennium Problem. Those are separate gates and require separate evidence.
