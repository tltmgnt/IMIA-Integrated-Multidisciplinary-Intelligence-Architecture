# Independent review dossier — Hodge Conjecture

Source locator: page 2, section 1: Statement

## Review status

**NOT REVIEWED — work packet only.** No reviewer, decision, signature, or mathematical conclusion is asserted by this dossier.

## Source and version bindings

- Authority: Clay Mathematics Institute.
- Official PDF URL: https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf
- PDF SHA-256 (verified against ingested artifact): `e308d945ea3cf5dad8b187a06509013712c467b589039eb41b365cc4c988f0c8`
- PDF byte count: 146894
- PDF page count (source register): 5
- Content-addressed artifact path: `artifacts/millennium/sha256/e3/e308d945ea3cf5dad8b187a06509013712c467b589039eb41b365cc4c988f0c8`
- Frozen transcription: `research/paper1/STATEMENT_FREEZE_AND_REVIEW.md`
- Transcription commit to review: `a6445c40d9b0d8e4dc450863cf2e2c2f1ff514e7`
- Campaign ID: `P1-HODGE`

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

- Check the universal scope over smooth projective varieties over C, all codimensions p, and all relevant rational cohomology classes.
- Verify the Hodge-type condition in H^(2p)(X,Q) intersect H^(p,p)(X), with the source's precise notation.
- Confirm the conclusion is a rational linear combination of classes of algebraic cycles of codimension p.
- Explicitly distinguish the rational Hodge conjecture from the integral Hodge conjecture; coefficients and codimension must not be changed.

## Decision record

- Decision: **PENDING**
- Corrections: **[none recorded; reviewer to complete]**
- Review evidence path: **[not supplied]**
- Evidence SHA-256: **[not supplied]**
- Signed at (UTC): **[not supplied]**
- Identity/signature verification method: **[not supplied]**

## Assurance boundary

This dossier supports independent **statement-fidelity review only**. ACCEPT does not prove a theorem, validate a candidate proof, establish independent reproduction, or resolve the Millennium Problem. Those are separate gates and require separate evidence.
