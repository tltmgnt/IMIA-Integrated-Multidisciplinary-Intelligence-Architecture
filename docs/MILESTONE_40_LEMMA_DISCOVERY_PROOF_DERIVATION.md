# Milestone 40 — Autonomous Mathematical Lemma Discovery & Proof Derivation Ω

## Objective

Advance IMIA from proof-readiness bookkeeping to a reproducible candidate-lemma
research workflow. The engine consumes candidate lemmas and proof strategies
from researchers or upstream agents, checks dependency structure, screens
implications against explicitly supplied finite assignments, and creates
prerequisite-first proof plans.

## Pipeline

1. Bind the campaign to a problem ID, exact target statement, and SHA-256 digest.
2. Ingest proposed lemmas with premises, conclusion, strategy, dependencies,
   proof obligations, and declared priority.
3. Validate candidate identity, relation syntax, and dependency graph.
4. Screen each implication (conjunction of premises implies conclusion) over
   the caller-supplied integer assignments.
5. Classify results as `REFUTED_WITHIN_DECLARED_DOMAIN`,
   `SURVIVES_BOUNDED_SCREEN`, or `NO_APPLICABLE_CASES`.
6. Build prerequisite-first derivation plans and rank candidates deterministically.
7. Pass surviving candidates to a separate proof-construction and verification
   workflow; do not promote claims here.

## API

```python
from imia.lemma_discovery import plan_lemma_discovery

campaign = plan_lemma_discovery(
    problem_id="p-vs-np",
    target_statement="Exact target theorem statement",
    target_digest="<sha256 of exact statement>",
    candidates=[{
        "candidate_id": "lemma-001",
        "problem_id": "p-vs-np",
        "statement": "Candidate lemma statement",
        "proof_strategy": "Induction / reduction / contradiction / ...",
        "premises": [{"coefficients": {"x": 1}, "sense": ">=", "rhs": 0}],
        "conclusion": {"coefficients": {"x": 1}, "sense": ">=", "rhs": 0},
        "proof_obligations": ["formalize domain", "prove intermediate bound"],
        "depends_on": [],
        "declared_priority": 5,
    }],
    assignments=[{"x": 0}, {"x": 1}],
)
```

The arithmetic relation language is intentionally narrow: integer linear
expressions compared with an integer right-hand side. This is a bounded
screening adapter, not a general symbolic algebra or theorem prover.

## Result semantics

- `REFUTED_WITHIN_DECLARED_DOMAIN`: at least one supplied assignment satisfies
  every premise and violates the conclusion.
- `SURVIVES_BOUNDED_SCREEN`: at least one supplied assignment satisfies the
  premises and none of the applicable supplied assignments is a counterexample.
- `NO_APPLICABLE_CASES`: no supplied assignment satisfies all premises.

Only surviving candidates are listed as eligible for a proof attempt. This
status is not a proof, a novelty judgment, or evidence of universal validity.
A bounded counterexample is scoped to the encoded implication and supplied
domain.

## Trust and limitations

- Candidate statements are caller-supplied; this milestone does not autonomously
  invent new mathematics or establish novelty.
- Proof strategies and priority are declarations, not independently validated.
- Derivation steps are structured proof plans, not completed proofs or Lean code.
- No Lean process is executed; no ProofRegistry mutation or TECT-X promotion occurs.
- Exact target digest binds the plan to the caller's statement string, but does
  not establish that it faithfully formalizes the official Millennium problem.
- Formal proof generation, semantic translation checks, independent
  reproduction, and Milestone 39 completion review remain downstream gates.

## Tests authored

Fourteen tests cover bounded survival, counterexample detection, empty applicable
domains, dependency ordering/cycles/missing references, duplicate IDs, problem
binding, malformed relations, missing variables, deterministic ranking,
candidate exclusion, digest validation, and deterministic output. Authorship
does not imply execution.
