# IMIA Ω — Unbounded Mathematical Research Cycle

**Status:** Implemented planning interface; no mathematical campaign is automatically executed and no Millennium problem is claimed solved.

## Why this cycle differs

Earlier cycles emphasized bounded campaign experiments, replay, formal builds, and verification infrastructure. This cycle separates three complementary tracks so that engineering validation supports mathematical discovery instead of displacing it.

1. **Mathematical discovery:** exact, analytic, structural, constructive, probabilistic, and conditional routes toward the full target statement.
2. **Verification engineering:** Rust for executable components and reproducible tooling; Lean for formal theorem statements and proof checking; exact computation, validated numerics, and independent checkers where appropriate.
3. **ResearchOS governance:** assumptions, source provenance, counterexamples, dependencies, falsification, independent review, and human-controlled claim-state decisions.

## Generate the cycle plan

After installing the project:

```python
from imia.millennium_cycle import research_cycle_plan, validate_research_cycle_plan

plan = research_cycle_plan(
    "2026-12-unbounded-cycle-01",
    total_execution_budget=600,
    per_problem_budget=100,
)
assert validate_research_cycle_plan(plan) == []
```

The returned plan includes all six registered campaigns, at least two materially different routes per problem, bridge obligations, falsification strategies, seven common deliverables, and governance controls. It is a plan, not an autonomous proof search or execution result.

## Campaign route portfolio

| Campaign | Route A | Route B |
|---|---|---|
| Riemann | Global analytic identities and zero-counting | Equivalent criteria and uniform positivity |
| Navier–Stokes | Scale-invariant a priori estimates | Vorticity, concentration, and depletion |
| Yang–Mills | Constructive continuum limit and RG | Nonperturbative spectral/correlation bounds |
| Hodge | Geometric cycle construction | Hodge structures, motives, and deformation |
| BSD | Descent and Selmer groups | L-functions, heights, and leading term |
| P versus NP | Uniform polynomial-time algorithm (P = NP) | General lower bounds (P != NP) |

The routes are research strategies, not claims that a known proof exists. Each includes a target, an unrestricted bridge obligation, and a falsification strategy. P versus NP deliberately retains both opposing directions.

## Required deliverables

- **D1 — Claim and quantifier specification:** exact domain, objects, quantifiers, hypotheses, and success criteria.
- **D2 — Proof-obligation graph:** dependencies, missing bridge lemmas, and explicit incomplete status until reviewed.
- **D3 — Unbounded route portfolio:** at least two distinct approaches per campaign, with assumptions and failure modes.
- **D4 — Uniform-bound program:** identify how dependence on truncation, discretization, prime cutoff, instance size, or time horizon is removed.
- **D5 — Formal assurance package:** pinned toolchains, exact theorem statements, axiom/dependency inventory, artifacts, and statement-fidelity review.
- **D6 — Evidence and counterexample dossier:** scope, parameters, provenance, reproducibility, adversarial cases, and non-implications.
- **D7 — Independent route execution:** persistent workstreams, exact targets, first research tasks, proof obligations, bridge tests, and falsification records for each route.
- **D8 — Intermediate theorem discovery:** explicit theorem statements, quantifiers, assumptions, proof dependencies, bridge obligations, and falsification tests; established lemmas are separated from open targets and conditional implications.
- **D9 — Adversarial theorem testing:** attack register for quantifiers, uniformity, encodings, reductions, model transfers, proof-system scope, formalization fidelity, and experimental overreach; no automatic mathematical claim promotion.
- **D10 — Cross-route synthesis:** traceability matrix linking all seven D7 routes, eight D8 theorem/bridge entries, and sixteen D9 attacks; shared obligations, incompatibilities, transfer gates, and fail-closed status preservation.
- **D11 — Independent reproduction:** frozen reproduction packages, explicit replay-versus-independent-reconstruction boundaries, reproduction state machine, provenance schema, falsification records, and independent statement-fidelity review.
- **D12 — ResearchOS evidence certification:** frozen statement and provenance binding, artifact-integrity verification, evidence-class coverage, independent reviewer attestations, strict certificate schema, Rust read-only verifier, and human-controlled fail-closed governance.

## Scope and execution policy

“Unbounded” means that the target domain and future mathematical routes are not restricted to the finite seed experiments. It does **not** mean infinite computation. Each execution has explicit resource budgets; those budgets constrain the run, not the theorem's quantifiers or the research scope.

A bounded result may serve as a lemma candidate, counterexample search, conjecture generator, certificate, or diagnostic. It cannot be promoted to a universal conclusion without a valid theorem-level bridge.

## Engineering and governance boundaries

- Rust remains the primary executable engineering language where appropriate.
- Lean remains the formal proof and theorem-verification environment; Rust tests are not Lean proofs.
- Formal compilation verifies an encoded artifact relative to its kernel, axioms, imports, and statement. Human review must establish that the statement matches the intended problem.
- Failed, inconclusive, and interrupted runs remain in the evidence record.
- No automatic claim promotion is permitted.
- Recheck official Clay problem status and formulations before each campaign.
- A merged PR, passing CI, finite experiment, or certificate verification is not a Millennium solution.

## Current implementation status

- **Implementation:** implemented as `src/imia/millennium_cycle.py`.
- **Validation:** covered by unit tests for six-track coverage, route diversity, P-versus-NP dual direction, budget/scope separation, and fail-closed validation.
- **Evidence:** this PR and its CI checks; no mathematical theorem is established by this software.
- **Limitations:** the planner does not fetch literature, execute proof searches, infer dependencies, run Lean, or decide theorem validity. Those require subsequent tool adapters and expert review.
- **Next action:** P versus NP D1/D2 are in [P_VS_NP_D1_D2.md](research/P_VS_NP_D1_D2.md), with the [proof-obligation graph](research/P_VS_NP_PROOF_OBLIGATION_GRAPH.json). D3 route portfolio and machine-readable matrix are in [P_VS_NP_D3_ROUTE_PORTFOLIO.md](research/P_VS_NP_D3_ROUTE_PORTFOLIO.md) and [P_VS_NP_D3_ROUTE_MATRIX.json](research/P_VS_NP_D3_ROUTE_MATRIX.json). These are research-planning artifacts, not proofs, and require independent review. D4's parallel positive-algorithm and negative-circuit theorem targets are in [P_VS_NP_D4_INTERMEDIATE_THEOREMS.md](research/P_VS_NP_D4_INTERMEDIATE_THEOREMS.md), with a machine-readable [intermediate-theorem matrix](research/P_VS_NP_D4_INTERMEDIATE_THEOREMS.json). D5's scoped Lean formalization and assurance boundary are in [P_VS_NP_D5_FORMAL_ASSURANCE.md](research/P_VS_NP_D5_FORMAL_ASSURANCE.md), with a [machine-readable formalization manifest](research/P_VS_NP_D5_FORMAL_ASSURANCE.json). D6's independent evidence ledger, adversarial counterexample register, statement-fidelity checklist, literature-barrier audit, and Lean axiom-audit protocol are in [P_VS_NP_D6_EVIDENCE_DOSSIER.md](research/P_VS_NP_D6_EVIDENCE_DOSSIER.md), with a [machine-readable evidence dossier](research/P_VS_NP_D6_EVIDENCE_DOSSIER.json). D6 is an evidence protocol, not a P-versus-NP result. D7's seven independent proof-route workstreams, first research tasks, bridge obligations, and falsification plans are in [P_VS_NP_D7_ROUTE_EXECUTION.md](research/P_VS_NP_D7_ROUTE_EXECUTION.md), with a [machine-readable route execution registry](research/P_VS_NP_D7_ROUTE_EXECUTION.json). D7 opens investigations; it does not report a proof or resolution. D8's intermediate theorem discovery register specifies eight theorem/bridge candidates, including the all-exponents/all-sufficiently-large-length quantifiers needed for an unrestricted circuit-lower-bound route, with proof dependencies and ResearchOS falsification controls in [P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.md](research/P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.md) and its [machine-readable registry](research/P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.json). D8 records established bridge schemas and open targets separately; it claims no P-versus-NP result. D9's sixteen-case adversarial theorem-testing register, branch-specific review requirements, evidence schema, and fail-closed promotion gates are in [P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.md](research/P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.md) and its [machine-readable attack registry](research/P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.json). D9 defines attacks and governance invariants; it does not certify a theorem or claim a P-versus-NP resolution. D10 connects the route, theorem, and attack registers through a cross-route dependency and compatibility matrix in [P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.md](research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.md) and its [machine-readable synthesis registry](research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.json). D10 is a traceability artifact, not a proof or a P-versus-NP result. D11 defines independent reproduction cases, a machine-readable evidence registry, and a strict reproduction-record schema in [P_VS_NP_D11_INDEPENDENT_REPRODUCTION.md](research/P_VS_NP_D11_INDEPENDENT_REPRODUCTION.md), [its registry](research/P_VS_NP_D11_INDEPENDENT_REPRODUCTION.json), and [the reproduction record schema](../schemas/research_reproduction_record.schema.json). D11 cases are pending; CI replay is not independent mathematical reproduction and no theorem is promoted. D12 adds a strict evidence-certificate schema, a six-case certification queue, and a read-only Rust verifier in [P_VS_NP_D12_EVIDENCE_CERTIFICATION.md](research/P_VS_NP_D12_EVIDENCE_CERTIFICATION.md), [its registry](research/P_VS_NP_D12_EVIDENCE_CERTIFICATION.json), and [the certificate schema](../schemas/research_evidence_certificate.schema.json). The verifier checks source-commit presence, evidence artifact bytes, required evidence-class coverage, and declared reviewer/governance gates; it does not establish mathematical validity or mutate claim state. All six D12 cases remain blocked pending actual independent evidence. D13 is mathematical review and release governance.
