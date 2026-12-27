# P versus NP: proof-obligation map and research gates

**Status:** Active strategy baseline  
**Scope:** Research planning and formalization order; not a proof of either P = NP or P ≠ NP.  
**Supersedes as the immediate priority:** D11-R05 explicit-index circuit generator. R05 is on hold in closed PR #955 and must not be resumed unless its prerequisites are explicitly reopened.

## 1. Correct the direction of the existing work

The D11-R03/R04/R04.1 line formalizes a bounded simulation direction:

`finite machine semantics -> finite-window transition -> Boolean circuit layers -> bounded-horizon output`

The established results are conditional on finite alphabets, a fixed machine transition relation, finite window/horizon, and explicit boundary/clearance hypotheses. R05 adds a generator parameterized by supplied local output circuits and explicit indices.

This is an **upper-bound/simulation** direction. It can help show that a time-bounded computation has a circuit representation. It does not prove that SAT, or any other NP-complete language, needs super-polynomial resources. In particular, a polynomial-size circuit construction is not a lower bound.

The repository itself records important missing concrete bridges:
- `ManyOneReduction.lean` defines an abstract `ComplexityModel` and explicitly does not instantiate concrete encodings or Cook-Levin.
- `PolynomialBounds.lean` formalizes polynomial growth, but explicitly does not establish computability or identify the function with the running time of a concrete machine.
- `ProgramCostModel.lean` is an operational interface, not itself a concrete Turing-machine transition system.
- `BinaryDecision.lean` has a concrete TM2 polynomial-time decider interface for binary languages.
- CNF serialization/decoder modules provide useful syntax and parser foundations, but they do not by themselves establish a complete Cook-Levin reduction from every NP machine.

These gaps must be closed before relying on abstract closure lemmas as a concrete P/NP separation argument.

## 2. Exact target theorem and dependencies

Use one fixed binary encoding and one concrete deterministic/nondeterministic Turing-machine model throughout.

Define `SAT_bin : List Bool -> Prop` as the language of valid binary encodings of satisfiable CNF formulas. Invalid encodings must be rejected by the total decoder/decision specification.

The direct separation target is:

`¬ BinaryP SAT_bin`

To derive `P ≠ NP` from this target, the repository must also prove, in the *same concrete model*:

1. `SAT_bin ∈ NP` using a polynomially bounded witness verifier.
2. `SAT_bin` is NP-hard under a concrete polynomial-time many-one reduction from every language in NP (Cook-Levin, with an explicit machine/input/time encoding).
3. P is a subset of NP in the same model.
4. The reduction and decider closure laws preserve the chosen binary encoding and polynomial bounds.

Then an assumed polynomial-time SAT decider would imply every NP language is in P, yielding P = NP. Contraposition gives the separation if `¬ BinaryP SAT_bin` is proved.

Do not substitute a theorem over an abstract `ComplexityModel` for these concrete obligations.

## 3. Ordered implementation program

### Gate A — Freeze and inventory
- Keep PR #955 closed/on hold; preserve its branch and commits as research artifacts.
- Record exact verified status of merged D11 results separately from unverified R05 work.
- Inventory the existing binary machine model, CNF syntax, total decoder, parser round trips, certificate verifier, and cost semantics.
- Identify one canonical binary representation. Eliminate parallel encodings or prove their polynomial equivalence before using them interchangeably.

**Exit criteria:** a dependency table linking every required theorem to an existing concrete definition or a named missing implementation.

### Gate B — Concrete SAT language
- Define validity, decoding, and satisfiability over `List Bool`.
- Make decoding total and fail closed on malformed input, truncated prefixes, invalid variable indices, and trailing garbage (unless the encoding explicitly permits it).
- Prove encode/decode round trip and size bounds in both directions needed by the reduction.
- Define a deterministic verifier and a witness representation for assignments.
- Prove verifier correctness: a formula is satisfiable iff some valid assignment witness is accepted.
- Prove witness length and verifier runtime are polynomial in the serialized input length.

**Exit criteria:** kernel-checked theorem `SAT_bin ∈ NP` in the concrete binary TM model, not merely an abstract witness predicate.

### Gate C — Concrete Cook-Levin reduction
- Fix the exact NP machine model and a time-bound convention.
- Encode the machine, input, and polynomial time bound without hiding machine-description or padding costs.
- Construct tableau variables and local transition/initial/acceptance constraints.
- Prove formula well-formedness and polynomial output length.
- Prove the reduction function is total and computable in polynomial time in the selected model.
- Prove both directions of correctness: accepting computation implies satisfiable formula; satisfiable formula implies a valid accepting computation.
- Account for the machine description, input, time-bound encoding, and every generated clause/literal in the size and runtime bounds.

**Exit criteria:** a concrete, kernel-checked Cook-Levin theorem establishing NP-hardness of `SAT_bin` in the same model used by `BinaryP` and the NP verifier.

### Gate D — Close the class-theory bridge
- Instantiate the abstract many-one reduction laws with the concrete binary machine model.
- Prove polynomial-time composition including intermediate encoding-size bounds.
- Prove SAT-in-P implies P=NP and the converse for the selected SAT language.
- Audit all quantifiers: every NP language/machine, every input, one global polynomial bound per machine, and no per-input constants.

**Exit criteria:** no abstract assumptions remain hidden in the concrete `P = NP iff SAT_bin ∈ P` theorem.

### Gate E — Attack the actual open lower-bound obligation
The remaining central theorem is `¬ BinaryP SAT_bin`. This is the hard part and is not implied by Gates A–D or by the finite-window simulation work.

Maintain separate, explicit research tracks:
1. **Direct time lower bounds:** identify a model-specific invariant or adversary that excludes every polynomial-time deterministic SAT decider.
2. **Circuit lower bounds:** investigate whether a sufficiently strong explicit lower bound for SAT (or a carefully chosen NP language) can be established. If used, first prove the concrete bridge from polynomial-time deciders to polynomial-size circuits, including machine-description and uniformity costs. A super-polynomial circuit lower bound is sufficient for non-membership in P but is stronger than necessary.
3. **Structural/communication/proof-complexity routes:** state exactly which model or resource each lower bound addresses and prove the transfer to deterministic polynomial time; do not confuse proof-system lower bounds with time lower bounds.
4. **Diagonalization and hierarchy routes:** formalize the diagonal language and its resource bounds; verify whether it lies in NP before claiming a P/NP separation. A language outside P is not enough unless its NP membership is established.

For every candidate proof, maintain:
- exact theorem statement and quantifier order;
- model and encoding;
- key lemma dependencies;
- known counterexamples or relativization/natural-proof/algebrization barriers where applicable;
- adversarial attempts to break assumptions;
- independent reproduction;
- explicit distinction between proved lemmas, conditional results, and conjectures.

**Exit criteria:** a complete proof of `¬ BinaryP SAT_bin` with all assumptions discharged in the concrete model. No milestone may be called a P-versus-NP result before this gate.

## 4. Proper role of the finite-window circuit line

Do not discard D11-R03/R04/R04.1. Preserve them as a possible supporting upper-bound bridge.

Before reopening R05:
- define the exact theorem for which its generator is needed;
- prove a concrete encoded transition-table-to-local-circuit compiler;
- include deterministic construction time and serialized output length, not only logical gate count;
- account for variable machine descriptions and alphabet/state encodings;
- prove acceptance preservation and total correctness end to end;
- demonstrate that the resulting theorem discharges a dependency in the selected lower-bound strategy.

If it does not discharge a named dependency in the lower-bound proof, do not prioritize it.

## 5. Engineering and evidence policy

- Rust is the primary executable implementation language for parsers, encoders, verifiers, generators, and certificate checking.
- Lean is the authority for formal theorem statements and kernel-checked proofs. Do not infer Lean correctness from Rust tests.
- Python may orchestrate experiments and independent checks; it is not a proof oracle.
- Every generated artifact carries a canonical input digest, tool/version metadata, deterministic configuration, and reproducible command.
- Keep tests for malformed inputs, boundary cases, adversarial encodings, resource exhaustion, and noncanonical representations.
- Require independent reproduction from a clean checkout and pinned toolchain.
- Record exact commit SHA and exact-head CI status. A queued check is pending, not passed; a successful PR head is not the same as a successful merge commit.
- No claim of P ≠ NP, P = NP, or a new lower bound without a complete proof satisfying the gates above.

## 6. Current status ledger

| Work item | Status | What it establishes |
|---|---|---|
| D11-R03 local/global finite-window circuit correspondence and size | Previously merged; verify exact current main before reuse | Bounded local transition/circuit correspondence and gate accounting |
| D11-R04 finite-horizon circuit unrolling | Merged and previously verified at PR head | Conditional finite-horizon circuit/semantic equivalence |
| D11-R04.1 boundary-safe transfer | Merged and previously verified at PR head | Composition with initial-clearance hypotheses |
| D11-R05 explicit-index generator, PR #955 | **ON HOLD; closed, not merge-ready** | Proposed generator relative to supplied local circuits; not a complete encoded-machine compiler |
| Gate A inventory and exact target | This document initiates it | Research plan only; no theorem proved |
| Gate B concrete SAT language | Not started | Required for concrete NP membership |
| Gate C Cook-Levin | Not started as a complete concrete bridge | Required for NP-hardness |
| Gate D concrete class bridge | Partially abstract only | Must be instantiated in one binary TM model |
| Gate E SAT lower bound | Open research problem | The central unresolved obligation |

## 7. Decision rule

At each next step, choose the smallest implementation that closes a named dependency in Gates B–E. Prefer exact definitions and testable interfaces before large theorem claims. If a proposed step only makes the bounded circuit simulator more elaborate without advancing a lower-bound dependency, defer it.

This program improves rigor and sequencing; it does not guarantee that the open lower bound can be proved. P versus NP remains unresolved.
