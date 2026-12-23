# IMIA Milestone 38 — Mathematical Hypothesis Testing & Proof Obligations Ω

## Purpose

M38 converts M37's evidence-linked `PROPOSED` hypotheses into explicit mathematical statements, finite-domain test records, and auditable proof obligations. It is a planning and bounded-testing layer, not an automatic theorem prover.

## Inputs

- A M37 hypothesis with a stable `hypothesis_id`, `status=PROPOSED`, a statement, and a basis containing evidence IDs.
- A structured statement containing a predicate, named variables, one explicit quantifier per variable, assumptions, a declared domain, and a conclusion.
- For finite testing, caller-supplied assignments and a predicate evaluator.

The structured statement is not assumed to be a correct translation of the natural-language hypothesis. Definition and statement-mapping review remain open obligations.

## Outputs

Six deterministic open proof obligations are generated:
1. Definitional precision and notation.
2. Assumption audit.
3. Domain justification.
4. Counterexample search.
5. Formal proof construction.
6. Independent verification and statement traceability.

Finite search produces one of:
- `REFUTED_WITHIN_DECLARED_DOMAIN`
- `NO_COUNTEREXAMPLE_FOUND_WITHIN_DECLARED_DOMAIN`
- `INCONCLUSIVE`

A counterexample is retained with the tested assignment. A false instance can refute the encoded statement only if the encoding, domain, and assumptions are correct. A search with no counterexample does not prove a universal statement. An interrupted or invalid evaluation is inconclusive.

## Formal artifacts

The engine can retain a formal source artifact and its declared checker metadata. It deliberately does not trust a caller-supplied `PASSED` label. The artifact remains `ARTIFACT_RETAINED_VERIFICATION_REQUIRED` until an external formal checker produces a reproducible record bound to the exact source, statement, assumptions, and toolchain.

No Lean compiler is invoked by this module. It does not create a `PROVEN` state, mutate the proof registry, or accept Millennium Prize Problem claims.

## Tests

The test module covers statement validation, evidence-basis requirements, deterministic proof-obligation structure, bounded counterexample outcomes, inconclusive evaluation, mismatch rejection, untrusted formal-check metadata, and non-mutation.

Tests are authored but must be executed in repository CI before merge. The M37 parent PR currently has an existing failing `test` check and two in-progress checks; M38 is stacked on its head and inherits that unresolved validation dependency.

## Limitations

- Finite assignment testing is not exhaustive unless the supplied domain is itself finite and completely enumerated, and even exhaustive enumeration proves only the encoded finite statement.
- The engine does not prove the source hypothesis and does not verify semantic equivalence between prose and structured statement.
- SHA-256 identifiers provide deterministic integrity fingerprints, not source authentication.
- Formal proof checking, independent reproduction, theorem mapping, and human review are separate gates.
