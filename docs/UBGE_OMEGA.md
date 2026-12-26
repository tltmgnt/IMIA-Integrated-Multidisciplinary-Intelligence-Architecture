# UBGE-Ω — Uniform-Bound and Generalization Engine

Status: initial Rust metadata/policy audit. Proof automation, reference authentication, and Lean integration are not implemented.

## Purpose

UBGE-Ω records the obligations that must be addressed before finite observations can support an unrestricted mathematical claim: theorem statement, quantified domain, explicit quantifiers, assumptions, competing proof routes, cutoff observations, uniformity obligations, falsification tests, and known counterexamples.

**Core rule:** finite computations may motivate a lemma, but they do not establish a universal statement. A bound that depends on a cutoff cannot be silently promoted to a cutoff-independent estimate.

## Rust crate

Location: `rust/ubge-omega`

Run its checks:

```bash
cargo fmt --manifest-path rust/ubge-omega/Cargo.toml -- --check
cargo test --manifest-path rust/ubge-omega/Cargo.toml
cargo clippy --manifest-path rust/ubge-omega/Cargo.toml --all-targets -- -D warnings
```

The crate uses only the Rust standard library. Its API accepts a `LemmaCandidate` and returns an `AuditReport`.

## Audit outcomes

- `BlockedMissingStatement`: theorem statement is empty.
- `BlockedMissingDomain`: quantified domain is absent.
- `BlockedMissingQuantifiers`: explicit quantifiers are absent or blank.
- `BlockedMissingUniformityObligation`: no uniformity obligation was supplied; absence is not evidence of uniformity.
- `BlockedCutoffDependence`: at least one required estimate explicitly depends on a finite cutoff.
- `BlockedMissingProofReference`: an obligation is unknown, incomplete, or lacks a non-empty provenance reference.
- `CandidateForHumanReview`: metadata is ready for human review only; it is not a proof acceptance.

Every report keeps `proof_accepted=false` and `claim_promotion_authorized=false`. A proof/derivation reference is provenance text only: this crate does not fetch, authenticate, or verify it. The dependence classification is supplied metadata and is not mathematically inferred by the engine.

## Method diversity

The candidate record preserves exact, analytic, structural, conditional, probabilistic, computational, and numerical routes. The initial implementation deduplicates route labels but does not rank or discard competing approaches.

## Research protocol

1. State the exact theorem, domain, quantifiers, and assumptions.
2. Record finite observations with cutoff and source provenance.
3. Identify every constant and whether it depends on the cutoff.
4. State each required limiting or uniform estimate and its parameter.
5. Register falsification tests and known counterexamples.
6. Keep alternative routes active.
7. Submit candidate obligations for human mathematical review.
8. Formalize accepted statements in Lean only after statement fidelity and assumptions are reviewed.

## Limitations and next steps

This is a metadata and policy audit, not a theorem prover, symbolic estimator, numerical engine, sandbox, or Lean bridge. It does not infer uniformity from data, authenticate references, verify proofs, or solve any Millennium problem. A `CandidateForHumanReview` result must never be interpreted as a verified theorem. Next stages include typed JSON interchange with IMIA's Python registries, property-based cross-language tests, source/provenance resolution, and Lean proof-obligation export.

 
## Six-campaign obligation intake

The Rust module `campaigns` defines typed profiles for the six registered campaign IDs:
Riemann, Navier–Stokes, Yang–Mills, Hodge, BSD, and P versus NP. Each profile lists
the mathematical specifications that must be frozen and campaign-specific uniformity
questions. These are intake requirements, not claims that the underlying estimates
exist or hold.

Use `campaign_profiles()` to enumerate the profiles and
`obligation_draft(CampaignId::...)` to create a fail-closed draft. A draft starts
with every specification unresolved and no theorem statement. It cannot report
specification completeness until a reviewed statement is supplied and every
required field is explicitly resolved.

`lean_intake_scaffold()` emits a comment-only Lean intake file. It deliberately
contains no theorem declaration, no admitted proof, and no proof-check result.
A human-reviewed proposition must be formalized separately; Lean compilation and
proof review remain distinct from this metadata intake.

Validation includes registry-ID parity, fail-closed draft behavior for all six
campaigns, and a check that the Lean scaffold is comment-only.

## Canonical input provenance

The six generated records under `research/paper1/ubge-obligations/` pin
`source_commit` to the full Git commit from which the canonical campaign
registry and all six W27.37 obligation ledgers were read. The accompanying
`source_commit_scope` states this boundary explicitly.

Generation obtains the current `HEAD` and fails if any declared source input
differs byte-for-byte from that commit. The `--check` mode reads the pinned
commit from the generated record, verifies that it exists in the Git object
database, and compares the working registry and ledgers with their exact bytes
at that commit. It also requires all six records to carry the same pin and
compares each generated JSON record and comment-only Lean intake with the
deterministic output.

This design keeps pull-request validation stable: CI checks the recorded source
revision rather than substituting the synthetic pull-request merge SHA. It
detects drift in the registry and six ledgers; it does not authenticate the
authors, validate external references, prove the target statements, or certify
mathematical correctness. A source pin is provenance, not proof.
## Official statement-source provenance

The six generated campaign records now include an official_statement_source
object populated from research/paper1/official-source-register.json. Each entry records the Clay
Mathematics Institute publisher, author, official PDF URL, document title,
page count, precise statement locator, retrieval date, and the corresponding
provisional transcription location in
research/paper1/STATEMENT_FREEZE_AND_REVIEW.md.

The Rust synchronizer fails closed if a source entry has the wrong campaign
identifier, a non-CMI URL, a missing author/title/locator, or a non-positive
page count. It also pins the source register and statement-freeze document in
the same Git source snapshot as the canonical campaign registry and six
obligation ledgers.

**Integrity boundary:** the official URLs and document metadata have been
checked, but the original PDF bytes have not been ingested into the repository.
Accordingly, source_bytes_sha256 is deliberately null and the records state
NOT_INGESTED_NO_PDF_HASH_CLAIM. A Git commit hash is not a PDF content hash.
The transcriptions remain
PROVISIONAL_TRANSCRIPTION_PENDING_INDEPENDENT_HUMAN_REVIEW; no human
reviewer signature is inferred from automated checks.

Each record also links the CMI update dated 2026-12-23. It distinguishes
announcements and ongoing scrutiny from accepted solutions or prize awards.
That context is provenance for institutional status reporting, not evidence
for or against any mathematical proposition.

The existing target_statement text remains the W27.37 ledger's draft target.
The official source is separately identified; the two must not be conflated.
All six records remain NOT_A_PROOF, all Lean intake files remain
comment-only, and claim promotion remains unauthorized.

### Official statement/transcription consistency gate

The campaign synchronizer now checks that each official-source register entry resolves
to its expected campaign anchor in `STATEMENT_FREEZE_AND_REVIEW.md`, and that the
frozen section contains the same registered author, exact title, and official CMI URL.
A wrong campaign anchor, mismatched title, author, or URL blocks synchronization.
This is a repository consistency check only: it does not fetch or authenticate the
PDF bytes, compare the transcription mathematically line-by-line with the PDF, or
constitute independent human review. PDF byte hashes remain null until original
source bytes are ingested; transcription review remains pending until a qualified
independent reviewer countersigns it.
