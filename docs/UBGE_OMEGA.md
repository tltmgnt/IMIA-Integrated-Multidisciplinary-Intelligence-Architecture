# UBGE-Ω — Uniform-Bound and Generalization Engine

Status: initial Rust reference implementation; proof automation and Lean integration are not yet implemented.

## Purpose

UBGE-Ω audits the bridge between finite observations and unrestricted mathematical claims. It records the full quantified domain, assumptions, competing proof routes, cutoff observations, uniformity obligations, falsification tests, and known counterexamples.

**Core rule:** finite computations may motivate a lemma, but they do not establish a universal statement. A bound that depends on a cutoff cannot be silently promoted to a cutoff-independent estimate.

## Rust crate

Location: `rust/ubge-omega`

Run its tests:

```bash
cargo test --manifest-path rust/ubge-omega/Cargo.toml
```

The crate uses only the Rust standard library. Its API accepts a `LemmaCandidate` and returns an `AuditReport`.

## Audit outcomes

- `BlockedMissingDomain`: unrestricted domain is absent.
- `BlockedMissingQuantifiers`: explicit quantifiers are absent.
- `BlockedCutoffDependence`: a required estimate depends on a finite cutoff.
- `BlockedMissingProofReference`: uniformity is unknown or no proof/derivation reference is supplied.
- `CandidateForHumanReview`: metadata is sufficient to request human review, not to accept a proof.

Every report keeps `proof_accepted=false` and `claim_promotion_authorized=false`. A proof reference is provenance, not proof validation.

## Method diversity

The candidate record preserves exact, analytic, structural, conditional, probabilistic, computational, and numerical routes. The initial implementation deduplicates route labels but does not rank or discard competing approaches.

## Research protocol

1. State the exact theorem, domain, quantifiers, and assumptions.
2. Record finite observations with cutoff and source provenance.
3. Identify every constant and whether it depends on the cutoff.
4. State the required limiting or uniform estimate.
5. Register falsification tests and known counterexamples.
6. Keep alternative routes active.
7. Submit candidate obligations for human mathematical review.
8. Formalize accepted statements in Lean only after statement fidelity and assumptions are reviewed.

## Limitations

This is a metadata and policy audit, not a theorem prover, symbolic estimator, numerical engine, sandbox, or Lean bridge. It does not infer uniformity from data, authenticate references, verify proofs, or solve any Millennium problem. The next stages are typed JSON interchange with IMIA's Python registries, property-based cross-language tests, and Lean proof-obligation export.
