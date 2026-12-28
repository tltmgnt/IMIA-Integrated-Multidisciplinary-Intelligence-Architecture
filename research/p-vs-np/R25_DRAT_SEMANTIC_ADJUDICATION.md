# R25 — DRAT Semantic Conformance and Independent Adjudication

**Track:** separate research track; does not replace or renumber E25.  
**Status:** research specification / implementation not started.  
**Base:** isolated branch `research/r25-drat-semantic-adjudication`.  
**Relationship to E25:** E25 is the scalable SAT benchmark campaign. R25 studies the semantics and adjudication of proof-checker outcomes. R25 may later provide a validation interface to E25, but no dependency or integration is assumed.

## 1. Research question

Can IMIA define an explicit, versioned proof-semantics profile and adjudicate checker outcomes so that (a) a valid derivation prefix is never confused with a complete UNSAT refutation, (b) every claimed complete refutation is independently checkable under the declared profile, and (c) disagreements are preserved and explained rather than settled by majority vote?

This is a checker-assurance question. It is not a proposed solution to P versus NP, and it does not assume that a new DRAT proof system is needed.

## 2. Research hypotheses

- **H1 — typed-outcome hypothesis:** a typed result model prevents the category error of treating “derivation accepted” as “UNSAT refutation verified.”
- **H2 — profile-explicitness hypothesis:** recording the exact proof semantics, parser grammar, checker mode, and terminal-empty-clause rule makes cross-checker disagreements classifiable.
- **H3 — adjudication hypothesis:** an evidence-based adjudication procedure can distinguish semantic disagreement, parser disagreement, unsupported syntax, operational failure, and actual checker defects without majority voting.
- **H4 — formal-boundary hypothesis:** a small Lean formalization can state and verify key logical implications independently of Rust/C++ test outcomes, while explicitly documenting any unverified bridge between executable parsers and the formal model.

Each hypothesis can be falsified. A failed hypothesis must remain in the research record.

## 3. Scope and explicit exclusions

### In scope
- A declared, versioned subset/profile of text DRAT.
- Derivation validity versus complete refutation validity.
- Parser and proof-operation semantics, including clause framing, deletions, multiplicity, and terminal empty clause.
- Rust primary executable model and independent C++17 implementation.
- Pinned external reference checker(s), with exact version and binary/source identity.
- Minimal positive, negative, boundary, and disagreement fixtures.
- Typed, provenance-bearing adjudication records.
- Lean definitions and proof obligations for the abstract semantics.

### Out of scope
- Claiming unrestricted DRAT compatibility before the full grammar and semantics are implemented and tested.
- Majority-vote acceptance across checkers.
- Treating a reference checker as an infallible oracle.
- Treating finite testing as proof of checker correctness.
- Treating a valid prefix as an UNSAT certificate.
- Any P versus NP conclusion, asymptotic SAT complexity claim, or claim that checker engineering resolves computational complexity.

## 4. Semantic model

The research distinguishes three layers:

1. **Syntactic well-formedness:** bytes decode and parse according to the declared input grammar.
2. **Derivation validity:** each proof operation is valid under the declared proof profile and current proof state.
3. **Refutation completeness:** the valid derivation establishes a terminal empty clause for the original formula under that profile.

A derivation may be valid without being a complete refutation. A complete refutation claim requires both a valid derivation and the profile's completion condition.

### Proposed Rust result type

```rust
enum ProofOutcome {
    ValidCompleteRefutation,
    ValidDerivationPrefix,
    InvalidSyntax,
    InvalidDerivation,
    UnsupportedProfileFeature,
    Inconclusive,
}
```

The type is a proposal. It must not be implemented as a cosmetic wrapper over a boolean. Each variant requires a documented constructor condition and evidence requirements.

- `ValidCompleteRefutation`: parser and derivation checks pass, and the profile's completion condition is met.
- `ValidDerivationPrefix`: all processed operations are valid, but the completion condition has not been met. This is not evidence of UNSAT.
- `InvalidSyntax`: the input cannot be parsed under the declared grammar.
- `InvalidDerivation`: parsing succeeds but a proof operation violates the declared semantics.
- `UnsupportedProfileFeature`: input uses a feature outside the implementation's declared profile; this is not equivalent to mathematical invalidity.
- `Inconclusive`: resource limit, crash, timeout, missing output, or ambiguous external result prevents adjudication.

A checker adapter must preserve its raw exit status, stdout/stderr, mode, and native result. Normalization must be explicit and versioned. Never infer a typed outcome from a single substring without a documented parser and tests.

## 5. Adjudication protocol

For each case:

1. Freeze exact CNF and proof bytes; calculate SHA-256 and byte counts.
2. Record the proof profile and grammar version before running any checker.
3. Run each checker with an explicit command vector, mode, resource limit, and identity.
4. Preserve raw output and process metadata.
5. Normalize each checker result through a checker-specific, versioned adapter.
6. Independently classify syntax, derivation validity, and completion status against the declared profile.
7. If results disagree, preserve the case as a disagreement; minimize it without overwriting the original.
8. Assign a cause only when supported by evidence: grammar mismatch, profile mismatch, semantic mismatch, adapter defect, checker defect, environment failure, or unresolved.
9. Require independent reproduction of the minimized case.
10. Publish the adjudication record, including unresolved uncertainty.

**No majority vote:** agreement among implementations is evidence of consistency, not a proof of correctness. A reference checker is evidence, not the semantic definition. The declared profile and its independently justified semantics govern the classification.

## 6. Evidence record

Proposed record identifier: `imia.drat.adjudication.v1`.

`A = (F, P, S, C, V, E, R)`

- `F`: exact formula bytes and digest.
- `P`: exact proof bytes and digest.
- `S`: immutable profile identifier, version, grammar, and completion rule.
- `C`: checker name, implementation/version, source revision or binary digest, command, mode, and environment.
- `V`: typed outcome plus raw checker result and normalization-adapter version.
- `E`: logs, test fixture, expected semantic classification, hashes, and adjudication rationale.
- `R`: reproduction identity, environment, replay result, and artifact digest.

The machine-readable schema must reject missing identities, digest mismatches, ambiguous outcome values, unsafe artifact paths, and unsupported profile identifiers. Raw evidence is immutable; corrections are appended as new adjudication events.

## 7. Formalization plan (Lean)

Formalize an abstract clause/proof state and profile-specific transition relation. Initial obligations:

- **L1 Parse soundness:** successful parsing yields an object represented by the declared grammar.
- **L2 Step preservation:** each accepted proof step preserves the profile's derivability invariant.
- **L3 Prefix non-entailment:** a derivation-prefix outcome alone does not imply unsatisfiability.
- **L4 Completion soundness:** a complete refutation under the formal profile implies the original formula is unsatisfiable.
- **L5 Outcome exclusivity:** a single adjudication event cannot simultaneously be complete-refutation and prefix-only.
- **L6 Profile separation:** unsupported syntax is not classified as a mathematically invalid derivation.
- **L7 Evidence binding:** the formal claim refers to the exact parsed formula/proof objects represented by the evidence digests, with the byte-to-model bridge separately specified.

Do not claim L1 or L7 from tests alone. The Lean model and the executable parser are separate until a verified refinement/translation theorem connects them. Any unproved assumption must be listed explicitly.

## 8. Implementation boundaries

- Rust owns the primary executable typed-outcome model and orchestration.
- C++17 is an independent implementation, not a Rust wrapper or shared parser library.
- Lean owns abstract semantics and proof obligations.
- External reference checkers are pinned comparators, not definitions of truth.
- Python may be used for research analysis or fixture minimization, but not as the primary executable verifier.
- E25 benchmark code is not modified by R25. Any future interface proposal is a separate reviewed change.

## 9. Prior-art baseline and novelty discipline

This research sits in a mature area. The following are direct or adjacent prior art and must be read before making novelty claims:

- **DRAT differential testing:** Forkel, Philipp, Rebola-Pardo, and Werner, “Fuzzing and Verifying RAT Refutations with Deletion Information” (2017): https://cdn.aaai.org/ocs/15492/15492-68682-1-PB.pdf
- **dratify:** Python and Rust engines, differential acceptance/rejection testing, comparison with DRAT-trim, and reproducible benchmarking: https://pypi.org/project/dratify/
- **rate:** Rust DRAT/DPR checker and independently checkable proof-incorrectness certificates: https://github.com/krobelus/rate
- **Verified DRAT checking:** Peter Lammich, “Efficient Verified (UN)SAT Certificate Checking”: https://link.springer.com/article/10.1007/s10817-019-09525-z
- **Verified LRAT checking:** Lammich, “Fast and Verified UNSAT Certificate Checking” (IJCAR 2024): https://link.springer.com/chapter/10.1007/978-3-031-63498-7_26
- **GRAT:** formally verified DRAT proof checker: https://satcompetition.github.io/2025/downloads/checkers/grat.pdf
- **DRAT operational/specification distinctions:** “Complete and Efficient DRAT Proof Checking”: https://imada.sdu.dk/~lcf/pubs/paper49.pdf
- **Unit deletion semantics:** “Frying the egg, roasting the chicken: unit deletions in DRAT proofs”: https://doi.org/10.1145/3372885.3373821
- **Reference implementation:** DRAT-trim: https://github.com/marijnheule/drat-trim

These works substantially overlap with differential testing, Rust checking, formal verification, proof-incorrectness certificates, and DRAT semantic discrepancies. R25 must not claim novelty for those ingredients individually.

**Potential contribution to investigate, not yet established:** a rigorously specified, typed, profile-aware adjudication record and workflow that preserves the distinction among syntax, derivation validity, refutation completion, unsupported features, and inconclusive execution, with a separately verified formal semantic layer and independently reproduced disagreements.

Novelty remains **unestablished** until a systematic comparison against the above works and further literature establishes a precise gap.

## 10. Deliverables and exit criteria

- R25-D1: reviewed semantic taxonomy and versioned profile.
- R25-D2: fixture corpus with isolated positive/negative controls.
- R25-D3: Rust typed-outcome implementation and unit/property tests.
- R25-D4: independent C++17 implementation and differential report.
- R25-D5: pinned reference adapters with explicit result normalization.
- R25-D6: Lean semantic model and proof-obligation status report.
- R25-D7: evidence schema, minimized disagreement archive, and independent replay.
- R25-D8: prior-art matrix and bounded novelty statement.

R25 is research-complete only when each deliverable has exact-commit evidence and limitations. An unresolved hypothesis is an acceptable research result if documented honestly.

## 11. Initial decision gates

Stop or revise the direction if:
- Existing prior art already provides an equivalent typed adjudication model and evidence workflow.
- The outcome taxonomy cannot be mapped consistently to the declared profile.
- The formal model cannot be connected to executable byte parsing without an unacknowledged trust gap.
- Independent implementations share enough code or assumptions that independence is illusory.
- The claimed contribution reduces to packaging existing checker comparisons without a defensible research question.

---
**Assurance statement:** R25 is a separate semantic-assurance research track. It neither changes the existing P-vs-NP research route nor modifies E25's scalable SAT benchmark implementation.
