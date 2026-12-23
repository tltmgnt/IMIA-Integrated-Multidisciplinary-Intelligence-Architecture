# IMIA M49 — Universal Millennium TGA, Proof Construction & Refutation Assurance Ω

## Objective

Connect the existing Millennium problem registry, proof-obligation infrastructure, and evidence governance into one fail-closed TGA interface. M49 creates auditable work decomposition and classifies proof/refutation artifacts without pretending that a registry or checker has solved a theorem.

## Scope

- Six active research tracks: Riemann, Navier–Stokes, Yang–Mills, Hodge, Birch–Swinnerton-Dyer, and P vs NP.
- Poincare is included separately as a historically solved proof-reconstruction benchmark, not a new research solution claim.
- Each active track receives a graph seeded from the current registered core obligations plus common source, statement-alignment, dependency, toolchain, independent-review, and community-acceptance gates.
- Reports explicitly label current statement summaries as research paraphrases, not verbatim Clay transcriptions. Exact PDF ingestion, source hashing, and semantic formalization remain open obligations.

## API

- `list_millennium_tracks()`
- `build_obligation_graph(problem_id)`
- `analyze_tga(problem_id, evidence=[])`
- `classify_evidence(record)`
- `evaluate_resolution_gate(problem_id, evidence=..., statement_ingested=..., semantic_alignment_reviewed=..., dependencies_closed=..., independent_reviews=..., community_acceptance_recorded=...)`

## Evidence policy

| Evidence | M49 treatment |
|---|---|
| Finite computation, numerical simulation, surrogate, bounded search | Computational support only; never theorem proof/refutation |
| Formal proof artifact | Candidate only after statement digest match, trusted checker pass, dependency closure, and axiom review; still requires independent mathematical review |
| Counterexample | Candidate only if official hypotheses are proved, target violation is proved, trusted checker passes, and two independent reviews are recorded |
| Equivalence proof | Both directions are recorded as candidate evidence; semantic scope review remains mandatory |

A digest proves byte identity, not correctness, source authenticity, semantic equivalence, reviewer identity, or independence. Caller-supplied metadata is not authenticated by this module.

## TGA output

The graph lists explicit open obligations. It does not infer missing lemmas, prove graph completeness, rank the probability of success, or infer theorem truth from experiments. The proof-validity field remains NOT_ASSESSED. A passing software gate produces only `RESOLUTION_CANDIDATE_REQUIRES_AUTHORITY_REVIEW`; it never declares an official Millennium resolution.

## Acceptance criteria

- All six open tracks plus the Poincare benchmark are registered.
- Each active problem has explicit target/core/common gate nodes.
- Finite experiments are rejected as proof/refutation evidence.
- Statement digest mismatch and unapproved axioms block proof candidacy.
- Counterexamples must satisfy the official hypotheses and violate the exact target.
- Independent reviews are required before counterexample candidacy.
- The final gate fails closed and never sets `official_resolution_declared=true`.

## Validation

```bash
PYTHONPATH=src pytest -q tests/test_millennium_tga_assurance.py
```

The test suite is authored for CI. This PR description does not claim local execution or passing CI.
