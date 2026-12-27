# P versus NP D7 — Independent Proof-Route Execution

**Artifact:** IMIA-PVNP-D7-001  
**Status:** Initial route-execution work packages opened  
**Claim state:** PROPOSED  
**Solution claim:** None

## 1. Purpose

D7 converts the D3 route portfolio into separately tracked mathematical investigations. Each workstream has a precise target, a first research task, a required proof artifact, a falsification plan, and a bridge test to the standard P-versus-NP question.

“Execution opened” means the research tasks and first analytical checks are recorded. It does not mean a proof search has discovered a theorem or that any open obligation is discharged. Literature facts and elementary implications are labeled separately from new results.

## 2. Shared target and frozen conventions

Use the standard language 3SAT over a fixed, polynomially balanced binary encoding of 3CNF formulas. Malformed strings are rejected. The positive target is one deterministic Turing machine deciding the language on every binary input with a single polynomial worst-case time bound. The negative circuit target uses a fixed Boolean basis (fan-in-two AND/OR and NOT), gate-count size, and the characteristic function of this same encoding.

A proposed change to the encoding or computational model creates a new versioned target and requires an explicit polynomial-equivalence theorem.

## 3. Independent workstreams

### D7-R1 — Uniform algorithm construction (P = NP branch)

**Target:** exhibit one deterministic TM M and constants c,k such that every input x is decided correctly and M halts within c(|x|+1)^k.

**First investigation:** decompose candidate algorithm claims into (i) representation/preprocessing, (ii) structural parameter computation, (iii) main solver, and (iv) fallback. For each phase derive a worst-case time and output-size recurrence. Determine whether the proposed parameter is globally bounded by O(log n), O(n^a), or another condition sufficient for a polynomial total bound; do not assume it.

**Required artifact:** complete pseudocode, machine model, total-correctness proof, runtime recurrence, and a single global polynomial bound.

**Falsification:** construct input families with increasing treewidth, pathwidth, backdoor size, clause interaction, and other parameters used by the algorithm. Search for hidden dependence in preprocessing and fallback.

**Current result:** no candidate unrestricted decider has been supplied. Workstream is OPEN; this is an analysis protocol, not an algorithm.

### D7-R2 — Unrestricted circuit lower bound (P != NP branch)

**Target:** for every k >= 1 and c > 0, there exists n0 such that for all n >= n0, every circuit computing the fixed 3SAT characteristic function has size greater than c(n+1)^k.

**First investigation:** formalize the implication chain:
- If 3SAT is in P, its deterministic polynomial-time decider has polynomial-size circuits at each input length.
- Therefore a superpolynomial lower bound against all circuits for this function excludes 3SAT from P.
- Since 3SAT is NP-complete, this yields P != NP.

The proof must establish the lower bound for the unrestricted circuit model, not a subclass.

**Required artifact:** explicit circuit model, all-length quantifiers, lower-bound theorem, machine-to-circuit simulation proof, and complete implication chain.

**Falsification:** test basis dependence, size measure, input encoding, quantifier strength, and whether the argument actually covers arbitrary circuits. Attempt oracle/algebrization and naturalness audits where applicable.

**Current result:** no unrestricted lower bound is known in this workstream. The implication chain is a conditional route, not a discovery.

### D7-R3 — Proof complexity

**Target:** investigate whether a universal lower-bound route through Cook–Reckhow proof systems can establish NP != coNP, which would imply P != NP.

**First investigation:** keep separate (a) lower bounds for one named proof system and (b) the universal claim that no polynomially bounded Cook–Reckhow proof system exists. Audit the quantifier over proof systems and the verifier/encoding definition.

**Required artifact:** exact proof-system definition, theorem quantifiers, system-specific results, and an explicit proof that the proposed universal statement follows from the work.

**Falsification:** search for alternate proof systems, simulation theorems, and encoding changes that invalidate a purported universal inference.

**Current result:** a lower bound for one system alone does not establish the universal target. No universal lower bound is supplied.

### D7-R4 — Communication complexity and lifting

**Target:** use a lifting theorem to transfer a communication lower bound into a computational model with a valid bridge to 3SAT.

**First investigation:** choose a concrete candidate gadget and lifting theorem only after writing all hypotheses: gadget size, promise, error model, communication measure, target circuit/formula/proof class, and loss in parameters.

**Required artifact:** complete theorem instantiation and a chain from communication lower bound to a model that actually excludes polynomial-time 3SAT.

**Falsification:** reverse the simulation direction, vary gadget assumptions, and test whether the conclusion is only a restricted-class lower bound.

**Current result:** no specific lifting theorem has been instantiated for unrestricted 3SAT circuits. Workstream remains exploratory.

### D7-R5 — Diagonalization and oracle methods

**Target:** identify a diagonal argument that defeats every polynomial-time machine without relativizing.

**First investigation:** translate each proposed lemma into its oracle relativization. Mark the first step that fails to relativize and explain why that step is nevertheless valid in the ordinary model.

**Required artifact:** machine enumeration, resource accounting, non-relativizing lemma, and a proof that the construction separates the unrelativized classes.

**Falsification:** attempt to relativize the entire proof; compare with the Baker–Gill–Solovay oracle worlds.

**Current result:** ordinary relativizing diagonalization cannot settle P versus NP. No sound non-relativizing diagonal lemma is supplied here.

### D7-R6 — Algebraic/geometric and structural complexity

**Target:** derive an obstruction in an algebraic or structural model and prove that it constrains unrestricted Boolean computation.

**First investigation:** fix the field, representation, symmetry restrictions, object-size measure, and encoding map. State exactly which Boolean functions/circuits are represented and quantify the translation overhead.

**Required artifact:** structural theorem plus a faithful representation theorem and a transfer bound to unrestricted circuits or Turing machines.

**Falsification:** remove each symmetry or representation restriction in turn; search for unrestricted circuits that evade the proposed obstruction; audit field and characteristic assumptions.

**Current result:** no unrestricted transfer theorem is supplied. Structural insight alone is not a P-versus-NP separation.

### D7-R7 — Algorithmic lower-bound interaction

**Target:** use algorithmic methods to prove lower bounds, while ensuring both source and target complexity classes match the P-versus-NP goal.

**First investigation:** map each theorem edge with source class, target class, circuit family, uniformity, and reduction direction. In particular, do not treat NEXP not-in-ACC as NP not-in-P/poly.

**Required artifact:** a class-preserving or explicitly quantified reduction that reaches the actual 3SAT target and unrestricted polynomial-size circuits, or a direct separation theorem.

**Falsification:** audit class inclusions, uniformity, advice, and simulation overhead at every edge.

**Current result:** Williams' NEXP versus ACC result is restricted-class progress and does not itself supply the required NP/P separation.

## 4. Shared route-execution record

Every attempt must produce a versioned record containing:
- route ID and run ID;
- exact conjecture/theorem statement and quantifiers;
- definitions, encoding, and computational model;
- prior results relied upon, with citations;
- proof idea and line-by-line obligations;
- assumptions, axioms, and dependencies;
- computations and code commit, if any;
- counterexamples and failed approaches;
- result class: PROVED_LEMMA, CONDITIONAL_LEMMA, COUNTEREXAMPLE, BLOCKED, or NO_PROGRESS;
- independent reviewer and reproduction status.

No result may be promoted based on a numerical score or the fact that an agent produced a proof sketch.

## 5. Cross-route synthesis rules

A result can move between workstreams only with a stated theorem connecting the source and target models. In particular:
- bounded-parameter SAT algorithms do not close R1 without a global polynomial bound;
- restricted circuit lower bounds do not close R2 without a transfer theorem;
- one proof-system lower bound does not close R3's universal target;
- communication lower bounds do not close R4 unless the lifting conclusion matches the desired model;
- oracle separations do not themselves separate unrelativized P and NP;
- algebraic obstructions do not close R6 without a Boolean-computation transfer;
- NEXP-versus-ACC does not imply NP-versus-P.

## 6. Initial execution assessment

| Workstream | First task status | Open bridge |
|---|---|---|
| R1 | Decomposition and global runtime audit specified | Uniform correct polynomial-time 3SAT decider |
| R2 | Conditional implication chain specified | Unrestricted all-length circuit lower bound |
| R3 | Universal/system-specific quantifiers separated | No polynomially bounded proof system |
| R4 | Lifting theorem instantiation requirements specified | Transfer to relevant unrestricted model |
| R5 | Relativization test specified | Sound non-relativizing diagonal lemma |
| R6 | Representation/transfer audit specified | Unrestricted Boolean lower bound |
| R7 | Class-edge audit specified | Reduction to the actual target classes |

This table records task initialization and mathematical gaps, not completed theorem proofs.

## 7. Acceptance criteria

D7 is accepted as an execution framework when:
1. all seven routes have separate workstream identities and precise first tasks;
2. both resolution branches and independent discovery remain active;
3. every route states a bridge to the target and a falsification plan;
4. result states distinguish proof, conditional result, counterexample, blocked, and no progress;
5. no open theorem is marked solved or supported without evidence;
6. exact commits and independent reproduction are retained.

**Conclusion:** D7 opens seven independent investigations and makes their missing mathematical bridges explicit. It does not establish P = NP or P != NP. D8 will focus on generating concrete intermediate theorem candidates from these workstreams and evaluating whether any candidate closes a genuine bridge.
