# P versus NP — Clay Curriculum and TGA-Ω Research Architecture

**Campaign:** `P-NP-TGA-OMEGA-RESEARCHOS`  
**Status:** Proposed research curriculum; P versus NP remains **OPEN**.  
**Solution claimed:** No. This is an IMIA/ResearchOS curriculum, not an official Clay Institute curriculum or endorsement.

## 1. Objective and mathematical boundary

Determine whether \(\mathbf P=\mathbf{NP}\) or \(\mathbf P\ne\mathbf{NP}\) through mathematically valid, model-explicit proof research. Benchmarks, heuristic performance, finite computation, agent consensus, and successful software builds are not substitutes for the required theorem.

Use a fixed binary encoding of finite strings and Boolean formulas. The default machine model is deterministic or nondeterministic Turing machines. A polynomial-time bound means fixed constants \(c>0\) and \(k\geq1\), independent of the input, with worst-case time at most \(c(|x|+1)^k\). Reductions are total deterministic polynomial-time many-one reductions with a membership biconditional for every input.

The campaign's established foundation is:
- \(\mathbf P\subseteq\mathbf{NP}\).
- SAT is NP-complete under polynomial-time many-one reductions (Cook–Levin).
- \(\mathbf P=\mathbf{NP}\iff SAT\in\mathbf P\).
- \(\mathbf P\ne\mathbf{NP}\iff SAT\notin\mathbf P\).
- For any NP-complete language \(B\), \(B\in\mathbf P\iff\mathbf P=\mathbf{NP}\).

These are established background results, not new discoveries of this curriculum. The repository's existing claim register, proof-obligation graph, evidence protocol, and Lean reduction interface remain authoritative; this curriculum links to them rather than replacing them.

## 2. Two independent, concurrent proof routes

### Equality route — construct a polynomial-time SAT decider

Find one fixed deterministic total Turing machine \(M\), and fixed \(c,k\), such that for every encoded input \(x\), \(M\) decides SAT and
\[
T_M(x)\leq c(|x|+1)^k.
\]
The proof ledger must cover totality (including malformed encodings under the selected convention), soundness, completeness, uniformity, worst-case runtime, parsing, preprocessing, arithmetic, memory operations, every subroutine, and polynomial-time reduction transfer.

A randomized, average-case, parameterized, promise, restricted-family, or subexponential algorithm does not discharge this obligation without a separate theorem transferring it to the exact deterministic worst-case target.

### Separation route — exclude every polynomial-time SAT decider

Prove that every deterministic polynomial-time Turing-machine decider fails to decide SAT on at least one input. The proof must quantify over all eligible machines and every fixed polynomial exponent/constant under the declared encoding and model.

The lower-bound argument must cover the full target language and valid hard inputs, preserve uniformity, and account for all model-simulation overhead. It must not conceal advice, oracle access, promises, distributions, or restrictions to a solver paradigm. A restricted circuit/proof-system lower bound is intermediate research unless a separate bridge theorem excludes all standard polynomial-time SAT deciders.

### Intermediate theorem route

Restricted circuit bounds, proof-system limitations, formula-family algorithms, width/depth trade-offs, and structural characterizations can be valuable. Every such result needs a transfer statement:
[
\text{Intermediate theorem}\Longrightarrow\text{exact open obligation reduced}.
]
If no implication is proved, classify it as an independent theorem or research lead—not as P versus NP progress.

Both primary routes remain active. Neither route can veto, absorb, or downgrade the other.

## 3. TGA-Ω gap analysis

Define the certified state \(S_t\) as the accepted claims, formal definitions, verified reductions, counterexample records, proof obligations, and independently reviewed artifacts at time \(t\). Let \(S^*\) be either a valid proof of equality or a valid proof of separation. Use
\[
\Delta\Omega_t=d_\Omega(S_t,S^*)=(G_s,G_c,G_d,G_k,G_e).
\]
This is a structured assurance-gap vector, not a calibrated scalar metric. Do not publish percentages or imply proximity to a solution.

| Gap | Meaning | Required evidence |
|---|---|---|
| \(G_s\) Structural | Missing global theorem establishing or refuting the class relation | Exact theorem with model, quantifiers, and scope |
| \(G_c\) Conceptual | Missing construction, invariant, or proof idea | Precise conjecture or construction with assumptions |
| \(G_d\) Derivational | Missing lemmas or invalid inference | Complete derivations and dependency closure |
| \(G_k\) Computational | Missing algorithmic, circuit, experiment, or formalization evidence | Reproducible bounded experiments and proven complexity bounds |
| \(G_e\) Epistemic | Missing provenance, independent review, or unresolved contradiction | Immutable artifacts, adversarial review, independent reproduction, human disposition |

A computational improvement may reduce implementation uncertainty without reducing the decisive structural gap.

## 4. Work packages

| Package | Objective | Exact acceptance boundary |
|---|---|---|
| WP-01 | Foundations, encodings, TM models, fixed polynomial bounds, verifier/NDTM equivalence, \(P\subseteq NP\) | Consistent definitions and proved equivalence under explicit encodings |
| WP-02 | SAT verification and Cook–Levin computation tableau | Both-direction correctness and polynomial construction bound |
| WP-03 | Reduction composition and SAT/3-SAT/Circuit-SAT transfer | Totality, domain/codomain, runtime and biconditional per reduction |
| WP-04 | Equality-route SAT algorithm discovery | One uniform decider, all-input correctness and fixed polynomial worst-case bound |
| WP-05 | Separation-route unrestricted lower bounds | Excludes every eligible deterministic polynomial-time decider |
| WP-06 | Relativization, natural-proofs and algebrization audits | State applicable barriers, assumptions and how the proposed method addresses them |
| WP-07 | Adversarial counterexample laboratory | Quantifier, boundary, runtime, reduction, model, nonuniformity and circularity attacks |
| WP-08 | Lean foundations and proof engineering | No `sorry` in accepted dependencies, axiom/import audit, clean pinned build, semantic review |
| WP-09 | Independent reproduction and reviewer enrollment | Qualified reviewers inspect exact immutable artifacts; no self-approval |
| WP-10 | Six-stage synthesis and publication dossier | Complete derivations, evidence, objections, review, limitations and TECT-X decision |

The machine-readable work-package register contains each package's deliverables, status and acceptance conditions.

## 5. TECT-X evidence gates

| Gate | Required evidence | Failure disposition |
|---|---|---|
| G0 Specification | Exact theorem, definitions, encoding, quantifiers, assumptions | REVALIDATE |
| G1 Dependencies | All cited lemmas and dependencies established | BLOCKED |
| G2 Adversarial | Counterexample, contradiction and literature attacks | ESCALATE |
| G3 Formal | Faithful formal proof/verification route and axiom audit | REVALIDATE |
| G4 Independent review | Qualified independent review of the exact artifact | BLOCKED |
| G5 Provenance | Immutable versions, source commits and reproducibility | REJECT |
| G6 Global determination | Proven implication to the global target and human decision | BLOCKED |

`ACCEPT` applies only to the precise bounded theorem claim that passed its gates. `REJECT`, `REVALIDATE`, `ESCALATE`, and `BLOCKED` retain distinct meanings. A restricted theorem can be accepted without accepting the Clay problem's resolution.

Non-negotiable controls:
- A generating agent cannot approve its own theorem.
- A test pass is not a proof; a finite search is not universal validation.
- Lean kernel acceptance proves the encoded proposition under its imports and axioms; human statement-fidelity review remains necessary.
- Failed, contradictory, interrupted and inconclusive evidence remains traceable.
- Formal verification, independent reproduction and expert review are distinct evidence labels.
- Human authorization is required for consequential publication and global claim promotion.

## 6. Twelve milestones / 36 weeks

| Milestone | Weeks | Focus and required outputs |
|---|---:|---|
| M1 | 1–3 | Turing machines, encodings, computability; formal model, encoding spec, problem set, counterexample report |
| M2 | 4–6 | P, NP, verifiers, polynomial bounds, reductions; verifier/NDTM equivalence and \(P\subseteq NP\) |
| M3 | 7–9 | SAT, Cook–Levin, NP-completeness; tableau, two-direction proof, polynomial bound |
| M4 | 10–12 | Circuits, simulation, uniformity/nonuniformity; circuit model and machine-to-circuit theorem |
| M5 | 13–15 | Proof complexity, SAT algorithms, structural decomposition; parallel route dossiers |
| M6 | 16–18 | Lean foundations; formal definitions, theorem builds, axiom audit |
| M7 | 19–21 | Equality-route discovery; candidate algorithm or documented negative result, correctness and runtime ledger |
| M8 | 22–24 | Separation-route lower bounds; unrestricted-scope and uniformity audit |
| M9 | 25–27 | Relativization, natural proofs, algebrization; barrier and adversarial dossiers |
| M10 | 28–30 | Independent reproduction and reviewer enrollment; immutable review packet and independent build |
| M11 | 31–33 | Cross-method synthesis; dependency-closed dossier and objection register |
| M12 | 34–36 | Publication-quality assessment; complete dossier and human TECT-X decision |

Every milestone requires a problem set, theorem/conjecture dossier, dependency graph update, Lean exercise or formal specification, counterexample report, and TECT-X evidence decision. Artifact generation alone does not complete a milestone.

## 7. ResearchOS agent contracts

| Agent | Authorized work | Prohibited inference |
|---|---|---|
| Literature | Retrieve and classify primary results | Search failure proves novelty |
| Decomposition | Extract lemmas, quantifiers and dependencies | A graph is a proof |
| Equality | Propose SAT algorithms and correctness arguments | Empirical scaling proves polynomial time |
| Separation | Develop lower bounds and bridge theorems | Restricted lower bound proves unrestricted separation |
| Counterexample | Attack claims and assumptions | No found counterexample means validation |
| Lean | Formalize exact propositions | Compilation proves semantic fidelity |
| Computational | Run bounded, reproducible experiments | Finite results prove asymptotic theorems |
| Independent verifier | Reconstruct and challenge proofs | Generator certification is sufficient |
| Epistemic auditor | Enforce provenance and TECT-X | Scores or consensus determine truth |

## 8. Formalization and evidence architecture

Reuse `formal/lean/IMIA/Complexity/ManyOneReduction.lean` and its explicit `ComplexityModel` interface. It formalizes abstract reduction laws and a conditional NP-completeness consequence; it explicitly does **not** provide a concrete Turing-machine cost model, binary SAT encoding, or Cook–Levin theorem. Do not represent that interface as the full P/NP formalization.

Target Lean layers:
1. Alphabet, encoding, machines, configurations and transition semantics.
2. Worst-case time and fixed polynomial bounds.
3. Languages, P, NP verifier and nondeterministic characterizations.
4. SAT syntax, assignment, evaluation and malformed-input convention.
5. Cook–Levin tableau and polynomial reduction.
6. Circuit families, simulation and lower-bound interfaces.
7. Equality and separation target propositions.
8. Assumptions, dependency graph, counterexamples and TECT-X evidence.

Accepted dependencies must contain no unresolved `sorry`, no unapproved axioms, and an explicit imported-axiom audit. Pin Lean and Mathlib; build from a clean environment. Separate proof-checker validity from formalization correctness.

Use the existing claim register, proof-obligation graph, evidence protocol, Paper1 ledgers, CampaignEvidenceRegistry and TECT-X authorities. Do not create parallel claim-state registries. Every evidence record must bind the exact proposition version, model, encoding, quantifiers, assumptions, source commit, artifacts and limitations.

## 9. Publication labels

Use the exact labels: `ESTABLISHED_RESULT`, `NEW_CONJECTURE`, `PARTIAL_THEOREM`, `RESTRICTED_MODEL_RESULT`, `COMPUTATIONAL_OBSERVATION`, `FORMALLY_VERIFIED`, `INDEPENDENTLY_REPRODUCED`, and `UNRESOLVED`. These labels are not interchangeable. In particular, formal verification does not imply independent review; neither alone resolves P versus NP.

## 10. Immediate implementation order

Start with WP-01 through WP-03 and the formal theorem interfaces, while allowing equality and separation discovery to proceed concurrently under the same fixed definitions. Then connect WP-07 and WP-06 to active work, and require WP-09/WP-10 before any consequential claim.

The campaign must not create a fabricated SAT solver. It must create a research system that distinguishes established theorem, conjecture, partial theorem, restricted result, bounded observation, invalid proof, and independently reviewed contribution.

**Decisive standard:** the equality route closes one uniform machine's all-input correctness and polynomial bound. The separation route closes the universal quantifier over all deterministic polynomial-time deciders. Everything else is supporting research, not the solution.
