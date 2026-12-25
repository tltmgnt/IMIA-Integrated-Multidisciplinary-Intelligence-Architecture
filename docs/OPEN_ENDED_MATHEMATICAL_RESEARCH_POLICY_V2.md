# IMIA Open-Ended Mathematical Research and Verification Policy v2

Schema: `imia.open-ended-mathematical-research-policy.v2`

Status: mandatory policy for the six-campaign research cycle.

## 1. Governing principle

The mathematical research target is the strongest mathematically meaningful formulation of the registered problem. Research must not be narrowed merely because a finite experiment, low-dimensional model, current implementation, benchmark, or proof assistant can handle only a restricted case.

The intended domain and quantifiers of a target theorem remain fixed unless an explicit, reviewed statement revision is recorded. Computational, software, time, or formalization limits are execution facts, not mathematical hypotheses.

## 2. Three independent control planes

1. **Exploration permission.** Uncertainty, missing evidence, conjectural status, failed candidates, and absence of a known proof do not prohibit internal mathematical exploration, alternative formulations, conjecture generation, or adversarial analysis.
2. **Execution permission.** Actual resource use, external services, physical-world actions, sensitive data, irreversible actions, and other consequential effects remain subject to operational controls and approval. Operational limits must be recorded as execution metadata and must never be misrepresented as restrictions on the theorem's domain.
3. **Knowledge acceptance.** Claims are promoted only when the exact statement, assumptions, derivation, evidence, formal status, independent review, and scope satisfy the applicable mathematical acceptance criteria.

Permission to explore or execute does not establish truth. Evidence acceptance does not retroactively limit what may be explored.

## 3. No artificial mathematical scope restrictions

Do not make any of the following a stopping condition or substitute for the target:

- finite samples, finite enumerations, small parameter ranges, low dimensions, toy models, fixed benchmark sets, or selected examples;
- fixed computational budgets, current tool capabilities, current formalization coverage, or the easiest available algorithm;
- a single proof strategy or a single mathematical discipline;
- a bounded certificate, numerical match, simulation, or passing software test presented as a universal result.

These methods remain useful as diagnostics, falsifiers, exact special cases, regression tests, or sources of conjectures. Each bounded result must state its exact domain, assumptions, parameter limits, method, precision/error controls, and the additional obligations required for generalization.

No finite computation is required merely to make a campaign appear active. When computation does not address a mathematically relevant question, prefer analytic or structural work.

## 4. Open-ended research escalation

Every campaign must be able to revisit these stages as new evidence warrants:

1. **Reproduce established knowledge:** verify the exact target statement, definitions, primary sources, theorem statements, hypotheses, and known results.
2. **Map structural gaps:** construct a dependency graph; distinguish missing definitions, lemmas, estimates, compactness arguments, regularity mechanisms, reductions, and unsupported assumptions.
3. **Compete candidate approaches:** develop materially distinct routes where relevant; record prerequisites, strengths, failure modes, and why unsuccessful routes fail.
4. **Generalize:** remove unnecessary assumptions, strengthen domains, identify necessary/sufficient conditions, and seek exact equivalences or structural characterizations.
5. **Construct and prove:** write complete derivations, expose every lemma and dependency, and identify every unproved step.
6. **Attack:** seek counterexamples, boundary cases, hidden circularity, quantifier mistakes, invalid limit exchanges, model mismatches, and adversarial interpretations.
7. **Formalize:** formalize exact useful propositions in Lean or another suitable system; preserve statement fidelity, imported axioms, dependencies, and incomplete goals.
8. **Independently reproduce:** seek a distinct derivation, implementation, toolchain, and qualified external reviewer; record actual receipts and discrepancies.
9. **Assure generality:** establish whether the result proves the original unrestricted target, only a special case, or a conditional statement.

The sequence is iterative, not a fixed linear pipeline. A failed approach remains part of the research record and may be revisited after a new formulation.

## 5. Method selection

Use only methods that are mathematically relevant to the campaign. Consider analytic, algebraic, geometric, topological, number-theoretic, functional-analytic, PDE, dynamical, combinatorial, probabilistic, computational, complexity-theoretic, constructive, categorical, spectral, operator-theoretic, variational, optimization, logical, model-theoretic, and hybrid methods as appropriate.

For each selected route, record: exact target proposition; applicability rationale; assumptions; known theorem dependencies; what the route proves; what it does not prove; generality; potential counterexamples; and connections to other routes. Do not add irrelevant checklist activity.

## 6. Campaign independence and statement control

The six campaigns are independent research programs. No assumption, source interpretation, proof step, candidate conclusion, or assurance state transfers between campaigns without an explicit typed dependency and review.

Every target statement must record:
- exact text and quantifiers;
- domain, structures, coefficient fields, regularity, boundary/initial data, computational model, and conventions as applicable;
- authoritative source and version/date checked;
- assumptions and definitions;
- statement hash and reviewer status.

A statement change creates a new version and requires re-evaluation of dependent candidates, obligations, formalizations, and evidence. Never silently weaken or strengthen the target.

## 7. Problem-specific target fidelity

- **Riemann Hypothesis:** all nontrivial zeros of the meromorphic continuation of the Riemann zeta function lie on the critical line. Finite zero checks do not prove the universal statement.
- **Navier–Stokes:** preserve the precise Clay formulation, including three-dimensional incompressible equations, domain, data, forcing, and solution/regularity requirements. Numerical stability does not establish global smoothness.
- **Yang–Mills:** distinguish construction of a nontrivial four-dimensional quantum Yang–Mills theory satisfying the required axioms from the positive mass-gap statement. A finite lattice model is not the continuum theory.
- **Hodge:** preserve smooth projective complex varieties, rational cohomology, the relevant codimension, and rational Hodge classes. Do not replace the rational conjecture with the integral Hodge conjecture.
- **Birch–Swinnerton-Dyer:** distinguish rank/order-of-vanishing equality from the full leading-coefficient formula and state all field, curve, and finiteness hypotheses.
- **P versus NP:** freeze the standard computational model and polynomial-time many-one reduction conventions. Restricted lower bounds do not establish the unrestricted separation.

These short descriptions are orientation aids. The official statement transcription and campaign-specific reviewed definition register govern formal work.

## 8. ResearchOS Ω / TECT evidence governance

For each claim retain an immutable or versioned record containing claim ID, exact statement, scope, assumptions, provenance, content hashes, supporting evidence, counterevidence, proof obligations, reproduction status, Lean/formal status, reviewer status, confidence/uncertainty, and state-transition rationale.

Allowed states:
`GENERATED`, `UNVERIFIED`, `UNDER REVIEW`, `SUPPORTED`, `REPRODUCED`, `VERIFIED`, `ACCEPTED`, `REJECTED`, `INCONCLUSIVE`, `FURTHER TESTING`, and `BLOCKED`.

Transitions require explicit evidence and acceptance criteria. A bounded experiment may support only its bounded claim. A Lean build validates only the encoded proposition relative to its kernel, axioms, and imports. A hash checks byte identity relative to a trusted digest; it does not establish source authenticity, correctness, or authorship. Software correctness is not mathematical truth.

## 9. Formal and computational requirements

Lean:
- formalize definitions and exact propositions where useful;
- prove reusable intermediate theorems;
- track `sorry`, admitted goals, axioms, imports, and theorem dependencies;
- compare the formal statement to the reviewed target, not merely a similarly named proposition.

SageMath and other systems:
- use exact arithmetic when possible;
- preserve source, code, dependency, environment, seed, input, output, and log digests;
- use a genuinely distinct reference formulation where useful;
- document numerical precision and error bounds;
- never call two implementations independent solely because their files or hashes differ.

Unavailable tools or failed installations must be recorded as unavailable/failed, not simulated or inferred.

## 10. Independent reproduction

A replay of the original code, an internal reference implementation, or a second test suite created by the same author is not external independent mathematical reproduction. External reproduction requires a distinct qualified verifier, disclosed conflicts, separate derivation or implementation as appropriate, controlled custody, exact inputs and versions, retained outputs, and an explicit review. If any of these are absent, report the result as pending or ineligible.

## 11. Deliverables and auditability

Each cycle should produce six separate workspaces and dossiers; candidate and alternative-formulation registers; proof-obligation and counterexample registers; computational/symbolic evidence; formalization reports; independent-reproduction packets; a cross-problem dossier; an evidence manifest; machine-readable results; a consolidated report; repository/CI evidence; and an unresolved-obligations report.

Generated outputs must be validated against schemas, have content hashes, identify the exact source commit and tool versions, and be retained in a reviewable branch/PR when appropriate. CI status must identify the exact commit and workflow run. A green workflow does not mean a campaign is mathematically solved.

If a deliverable cannot be produced, record the attempt, actual execution, evidence, failure/unavailability, reason, and next technically justified action.

## 12. Success definition

A cycle may be successful as research execution while all six target problems remain unresolved. Success means legitimate exploration was performed, meaningful mathematical progress or a precise obstruction was recorded, candidate arguments were attacked, evidence was preserved, and assurance states accurately reflect what is known.

The objective is rigorous progress toward unrestricted mathematics, not maximizing bounded test counts, green checks, or unsupported claims.
