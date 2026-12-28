# P vs NP Evidence Protocol

**Status:** Proposed research protocol; not a mathematical result.  
**Scope:** Evidence attached to a specific P vs NP claim, obligation, experiment, or proof artifact.  
**Solution claimed:** No.

## Purpose

This protocol extends the existing IMIA claim register, proof-dependency registry, campaign evidence registry, and Millennium workspace. It does not create a second claim-state authority. Each evidence record must point to an existing claim or proof obligation and preserve the exact proposition version it is intended to support or challenge.

The protocol distinguishes evidence integrity from mathematical validity. A digest detects changes to retained bytes; it does not authenticate the author, establish source reliability, prove independent execution, or show that evidence entails a theorem.

## Required record

Validate each record against `P_VS_NP_EVIDENCE_RECORD.schema.json`.

1. **Identity and target:** stable evidence ID, claim ID, obligation ID where applicable, exact claim statement, and SHA-256 of its canonical UTF-8 statement.
2. **Evidence class:** formal proof, mathematical derivation, literature/source review, computational experiment, counterexample, independent reproduction, or human review.
3. **Method and scope:** question tested, model, encoding, quantifiers, assumptions, restrictions, and explicit exclusions.
4. **Provenance:** source or artifact locator, content digest, repository commit, toolchain, dependency lock, operator, environment, command, configuration, input digest, seed, and resource budget as applicable.
5. **Result:** raw output artifact, output digest, observed result, expected result, and interpretation separated from the raw observation.
6. **Falsification:** counterexamples searched, adversarial cases, failed runs, known failure modes, and unresolved alternatives.
7. **Reproduction:** independent run reference, implementation/operator/environment distinctions, comparison method, and exact differences. A reproduction receipt is not a proof of the mathematical proposition.
8. **Review:** reviewer identity or pseudonymous reviewer ID, expertise/context, conflicts declaration, review date, findings, and disposition. Do not fabricate reviewer identities or approvals.
9. **Limitations:** scope boundaries and the precise claims the evidence does not establish.

## Evidence classes and interpretation

| Class | Can support | Cannot establish by itself |
|---|---|---|
| Mathematical derivation | A human-checkable argument within stated premises | Correctness without review of every inference |
| Formal proof | The encoded Lean proposition under its imports and axioms | That the encoding faithfully states the intended theorem |
| Computational experiment | Reproducible observations on the recorded finite inputs | An unrestricted theorem or asymptotic bound |
| Counterexample | Refutation of the exact universal claim when valid | Refutation of a different or stronger claim |
| Literature review | Provenance and context for cited results | Novelty or correctness without source examination |
| Independent reproduction | Repeatability of the specified artifact/result | Mathematical truth or independence merely from different labels |
| Human review | Recorded expert assessment and objections | A substitute for a proof |

## Claim linkage and state governance

- Evidence records are append-only by ID. Corrections create a superseding record; do not silently overwrite a prior result.
- A changed claim statement creates a new claim version and requires reassessment of linked evidence.
- Evidence registration, hashing, schema validation, successful CI, and Lean compilation do not automatically promote a claim.
- Claim transitions remain governed by the existing ProofRegistry and TECT review process.
- `SUPPORTED_WITHIN_DECLARED_SCOPE`, `FORMALLY_VERIFIED`, and `INDEPENDENTLY_REPRODUCED` describe distinct dimensions. They are not synonyms and must not be collapsed into a single "proved" label.
- Negative, failed, inconclusive, and interrupted results are retained and linked to the relevant claim.
- Evidence that challenges a claim must be linked as well as evidence that supports it.

## P vs NP-specific controls

Every P vs NP evidence record must identify whether it concerns the positive branch (a uniform deterministic polynomial-time SAT decider), the negative branch (an unrestricted lower bound), shared foundations, or a bounded exploratory experiment.

For a proposed positive result, record the exact machine, input encoding, correctness proposition for all inputs, worst-case runtime function, constants/exponents, and proof that every operation is included in the bound. Finite benchmarks do not discharge the universal runtime obligation.

For a proposed negative result, record the exact computational model, quantified machine/family class, lower-bound statement, and any restriction on circuits, proof systems, uniformity, or oracle access. A restricted-model lower bound does not transfer to unrestricted P vs NP without a separately proved bridge theorem.

Keep Boolean P vs NP distinct from arithmetic VP vs VNP. No analogy or result transfer is permitted without an explicit theorem.

## Acceptance checklist

- [ ] Claim and obligation IDs resolve to the existing registries.
- [ ] Exact statement and statement digest are retained.
- [ ] Assumptions, model, encoding, and quantifiers are explicit.
- [ ] Raw inputs, outputs, commands, budgets, seeds, and toolchains are retained where applicable.
- [ ] Digests are recomputed from the retained bytes.
- [ ] Failed and contradictory evidence is retained.
- [ ] Reproduction differences are reported, not hidden.
- [ ] Review status is truthful and independently attributable.
- [ ] Scope limitations and non-implications are explicit.
- [ ] No automated promotion or Millennium solution claim occurs.

## Current disposition

This protocol defines the next evidence-capture contract. It does not assert that the existing P vs NP experiments have been retroactively captured in this format, that an independent reproduction has occurred, or that any open proof obligation has been discharged.
