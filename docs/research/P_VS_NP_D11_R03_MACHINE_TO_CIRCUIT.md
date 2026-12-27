# D11-R03 — Concrete single-tape machine-to-circuit construction

**Artifact:** IMIA-PVNP-D11-R03-001  
**Status:** construction derived; formal machine-to-circuit transfer remains open  
**Evidence class:** independent derivation (mathematical construction + Lean arithmetic sublemma)  
**Claim state:** PROPOSED  
**Solution claim:** false

## 1. Frozen machine and circuit models

Fix one deterministic, one-tape Turing machine M with:
- finite state set Q and finite tape alphabet Γ;
- a two-way-infinite tape, head initially at cell 0;
- input word x of length n initially written in cells 0,...,n-1, with blanks elsewhere;
- head movement in {-1,0,+1};
- deterministic transition function;
- designated accepting and rejecting halting states.

Make halting states absorbing without changing the decision: after halting, the state, head, and tape remain unchanged. Let T=T(n) be a fixed integer upper bound on the number of transitions before M halts on every input of length n. Assume T(n)≥n.

The circuit basis is fan-in-two AND and OR plus NOT. Circuit size is gate count. The circuit C_n has n input bits and one output bit, and must compute M's decision on every n-bit input.

## 2. Configuration window

Only cells in I_{n,T}={-T,-T+1,...,n+T} are needed. The window has W=n+2T+1 cells. The head starts at 0 and moves at most one cell per transition, so during the first T transitions it cannot leave [-T,T], which is contained in I_{n,T}. The input cells are also contained in the window.

At every time layer t, encode each cell j by:
- one-hot symbol indicators S(t,j,a), for a∈Γ;
- one-hot head/state indicators H(t,j,q), for q∈Q, meaning that the head is at j and the machine state is q.

The machine and alphabets are fixed, so the number of indicators per cell is a constant independent of n and T.

## 3. Local transition circuit

For each cell j, its next symbol is a fixed Boolean function of the current symbol at j and whether the head/state marker is at j. If the head is absent, the symbol is copied; if present, the finite transition table determines the written symbol.

The next head/state marker at j is a fixed Boolean function of the current head/state markers and scanned symbols at j-1, j, and j+1. A transition can move the head by at most one cell. The finite state set and tape alphabet are fixed, so each output indicator is a Boolean function of a fixed number m_M of input indicators.

Every Boolean function on a fixed number m_M of bits has a fan-in-two AND/OR/NOT circuit of constant size: use its disjunctive normal form, with at most 2^{m_M} minterms and at most m_M literals per minterm. The resulting gate bound depends on M but not on n,T,j,or t. Let K_M be a single constant large enough for all local outputs and the final output reduction per cell.

Unroll this local circuit for T layers and all W cells. The initial layer is wired directly from the n input variables and blank/state/head constants. The final output is the OR of the accepting-state head indicators over all cells; a binary OR tree uses at most W-1 gates. Absorbing halting states ensure this output is correct even if M halts before exactly T steps.

Boundary cells cause no missing transition: at every layer t<T the head is at distance at least one from the outer reachable boundary, so the local update for all reachable configurations is determined by cells in the declared window.

## 4. Gate-count bound

There are W cells and T transition layers. Each cell/layer uses at most a machine-dependent constant number of gates. Initialization and final acceptance aggregation are O(W). Increasing K_M if necessary gives

|C_n| ≤ K_M (T+1)(n+2T+1).

Because T≥n,

n+2T+1 ≤ 3(T+1),

so

|C_n| ≤ 3K_M(T+1)^2.

The Lean file formal/lean/IMIA/PvsNP/SingleTapeCircuitArithmetic.lean proves the rectangle inequality and its polynomial-bound corollary. The additional formal/lean/IMIA/PvsNP/LocalBooleanDNF.lean proves that every fixed finite Boolean local-update output has an exact semantic truth-table/DNF representation. This establishes existence and correctness of a truth-table representation for a finite local Boolean function, but it does not yet define a gate-level circuit DAG, prove a gate-count bound, instantiate the Turing-machine transition table, or establish configuration-to-circuit correspondence.

If T(n)≤c(n+1)^d for fixed c,d, then T(n)+1≤(c+1)(n+1)^d and hence

|C_n|≤3K_M(c+1)^2(n+1)^(2d).

This is a polynomial-size circuit family.

## 5. Uniformity

The construction is uniform for a fixed machine M when the integer time bound T(n) is itself computable from n in polynomial time: output the regular layered wiring pattern, the fixed local transition subcircuits, and the initial/final wiring. The description length and construction time are polynomial in |C_n|. If a time-bound function is supplied only existentially and is not effectively computable, the argument as stated gives an existence family but does not by itself certify a uniform circuit generator. This dependency must remain explicit.

## 6. Relation to the repository's Lean machine model

The repository's Turing.FinTM2 interface models finitely many stacks and its time-bounded output relation. It is not definitionally the one-tape machine fixed above. No theorem in this artifact transfers arbitrary FinTM2 executions to the one-tape model or proves a polynomial-overhead compiler between them.

Accordingly, this D11-R03 artifact is scoped to the conventional deterministic one-tape model above. A separate formalization/transfer obligation is required before using it as a theorem about FinTM2 or any different machine convention.

## 7. Falsification and acceptance checklist

- [x] Freeze deterministic one-tape model, tape alphabet, state set, head movement, input/output convention, and circuit basis.
- [x] Bound the relevant tape window by n+2T+1 cells.
- [x] Give local transition dependencies and explain why their circuit size is machine-constant.
- [x] Account for initialization, all T layers, halting, and final output reduction.
- [x] Derive an explicit O(T²) gate-count bound under T≥n.
- [x] Formalize the size arithmetic independently in Lean.
- [ ] Compile all D11-R03 Lean artifacts in the pinned repository toolchain.
- [x] Prove the generic finite-input truth-table/DNF representation theorem for each local Boolean output.
- [ ] Independently formalize the configuration-to-circuit correspondence.
- [ ] Independently verify the uniform circuit generator and its encoding.
- [ ] Complete second-person statement-fidelity review.

## 8. Status and limitations

The written construction supplies a concrete standard-model derivation and the Lean arithmetic file checks its asymptotic size step. The full machine-to-circuit theorem is not marked formally verified because the configuration encoding, concrete transition-table instantiation, gate-level circuit construction, and local transition correspondence have not yet been formalized in Lean. The DNF result is a semantic representation theorem, not yet a circuit implementation theorem. It does not prove any lower bound, and it does not establish P≠NP.

**D11-R03 state:** IN_PROGRESS — mathematical construction documented; formal correspondence and independent review outstanding.


## D11-R03 circuit syntax increment

The formal library now includes `IMIA.PvsNP.BooleanCircuit`, an explicit
formula-tree language with input wires, Boolean constant sources, NOT, AND,
and OR constructors. It defines a Boolean evaluator and a logical gate-count
measure (input and constant sources contribute zero; each logical connective
contributes one). A pointwise input-extensionality theorem establishes that
equal input assignments produce equal circuit outputs.

This is a representation/evaluator foundation, not yet a DNF compiler. The
following obligations remain open: compile finite truth-table DNF into this
gate language; prove compiler correctness and a gate-count upper bound;
instantiate the local transition function; encode machine configurations;
prove one-step and repeated-step correspondence; and establish effective
uniform generation from a supplied time-bound algorithm. The formula-tree
representation also does not yet exploit DAG sharing, so any eventual size
claim must state whether it measures formula trees or circuits with shared
subexpressions.


## D11-R03 explicit DNF-to-formula compiler increment

The formal library now includes `IMIA.PvsNP.BooleanDNFCompiler`. Its input
is an explicit finite list of terms, each represented as a list of signed
input literals. It compiles each literal to an input or negated input,
conjoins each term, and disjoins the terms using the formula-tree syntax from
`BooleanCircuit`.

The Lean obligations state:
- literal evaluation agrees with the signed-literal predicate;
- each compiled minterm evaluates as the conjunction of its listed literals;
- the compiled DNF evaluates as the disjunction of the supplied terms.

The theorem is intentionally about the explicit term-list representation.
It does not yet enumerate all satisfying assignments of an arbitrary Boolean
function, connect that enumeration to `TruthTableDNF`, or prove a general
machine-dependent constant gate bound. The representation is a formula tree:
repeated literals and subexpressions are counted repeatedly, with no DAG
sharing. For an input width m, a full truth-table DNF can contain up to 2^m
terms, each with up to m literals; it is exponential in variable m. The
constant-size local-transition conclusion is available only after the
machine's local input width is frozen as a machine-dependent constant.

**Compiler status:** semantics formalized for explicit DNF lists; pinned Lean
compilation and proof replay pending. D11-R03 remains IN_PROGRESS.


## Full finite truth-table compiler increment

The new Lean module `IMIA.PvsNP.TruthTableCircuitCompiler` connects a finite
Boolean function to the explicit DNF compiler:

1. Each Boolean assignment is encoded as a complete signed-literal minterm.
2. The finite set of assignments on which the function is true is enumerated.
3. The explicit DNF compiler turns those minterms into formula-tree syntax.
4. A correctness theorem states that the resulting formula evaluates to the
   original Boolean function on every assignment.

The proof obligations separately characterize an assignment's own minterm
and show that no other assignment satisfies it. This is a semantic finite
truth-table construction, not yet a machine-transition instantiation.

**Size limitation:** the satisfying-assignment list can contain up to
`2^m` terms for an input width of `m`, with `m` literals per term.
The formula-tree compiler duplicates all occurrences. Thus the generic
bound is exponential in variable `m`; a constant local gate bound follows
only after the local interface width is fixed as a machine-dependent
constant. No DAG sharing or machine-specific constant calculation is
claimed here.

**Validation status:** exact-head pinned Lean compilation and CI pending.
D11-R03 remains IN_PROGRESS until the local transition interface is
instantiated and the configuration/unrolling/uniformity bridges are proved.


## Truth-table compiler repair and eventualities record

The first exact-head validation exposed three defects in the initial compiler
increment: the finite-set conversion used classical noncomputable enumeration
without marking the definition noncomputable; the minterm uniqueness proof
did not establish list membership; and the satisfying-row proof did not
explicitly connect list enumeration to finite-set membership. These were
implementation/proof defects, not reasons to weaken the validation gate.

The repair now:
- marks satisfying-minterm enumeration noncomputable because it uses
  Finset.toList;
- proves the selected literal belongs to the assignment's List.ofFn minterm;
- derives minterm uniqueness from List.all membership;
- proves the satisfying-row result by explicit finite-set/list membership
  and the two Boolean cases;
- retains the formula-tree compiler correctness theorem as a separate bridge.

### Eventualities matrix

| ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| TT01 | Zero-width assignment | Empty minterm; semantics handled by empty conjunction | Formal replay pending |
| TT02 | All-false Boolean function | Empty satisfying-row list; compiled false formula | Formal replay pending |
| TT03 | All-true Boolean function | Every finite assignment enumerated | Formal replay pending |
| TT04 | Single satisfying assignment | Exactly one complete minterm | Formal replay pending |
| TT05 | Multiple satisfying assignments | Disjunction of complete minterms | Formal replay pending |
| TT06 | Assignment matches its own minterm | Minterm evaluates true | Theorem added; replay pending |
| TT07 | Different assignment | Complete minterm evaluates false | Characterization theorem added; replay pending |
| TT08 | Duplicate rows | Finset enumeration is duplicate-free | Follows from finite-set representation; replay pending |
| TT09 | Reordered input coordinates | Coordinate-indexed minterm preserves assignment semantics | Covered by characterization theorem; replay pending |
| TT10 | Formula compilation | Compiled formula equals original function pointwise | Theorem added; replay pending |
| TT11 | Exponential truth-table size | No polynomial bound claimed in variable width m | Documented limitation |
| TT12 | Machine-local interface | Width must be fixed before a machine-constant bound is claimed | Open obligation |

The exact-head pre-adversarial sandbox passed on the preceding candidate
commit, but that result does not validate the subsequent proof repair.
The corrected candidate requires a fresh exact-head sandbox and pinned Lean
build. D11-R03 remains IN_PROGRESS until those checks and the remaining
machine-configuration, transition, unrolling, and uniformity obligations
are closed.


## Explicit formula-tree gate-count increment

The new Lean module `IMIA.PvsNP.BooleanCircuitSize` adds a separate size
analysis for the actual formula-tree compiler. It proves compositional bounds
for conjunction and disjunction folds, at most one NOT gate per signed
literal, and at most two gates per literal for each compiled minterm. For an
explicit DNF with `r` terms and total literal count `L`, the compiler bound
is

```
gateCount(compileDNF(terms)) ≤ 2L + r.
```

For a truth-table DNF over `m` Boolean inputs, there are at most `2^m`
satisfying rows and each complete minterm has exactly `m` literals. The
resulting formula-tree upper bound is therefore

```
gateCount(compileTruthTableDNF(f)) ≤ (2m + 1) 2^m.
```

This makes the dependence on the local interface width explicit. For a
particular fixed machine, if the local transition function is represented on
a fixed number `m_M` of Boolean inputs, this expression is a constant
depending on that machine. It is still not a polynomial bound when `m` is
treated as an unrestricted input parameter. The theorem counts formula-tree
gates and does not use DAG sharing.

**Remaining bridge:** define the frozen machine's concrete local Boolean
input/output interface, instantiate its transition table, and prove that
the local outputs agree with the one-step configuration update. This size
lemma alone does not establish that correspondence, the T-layer simulation,
or uniform generation. D11-R03 remains IN_PROGRESS.


## Compiler pipeline — visual audit

```mermaid
flowchart TD
  A["Boolean function f : {0,1}^m → {0,1}"] --> B["Enumerate satisfying assignments"]
  B --> C["At most 2^m complete minterms"]
  C --> D["Compile signed literals"]
  D --> E["AND-fold each minterm"]
  E --> F["OR-fold the term list"]
  F --> G["Formula tree"]
  G --> H["Gate bound: 2L + r"]
  H --> I["Truth-table bound: (2m + 1)·2^m"]
```

### Inductive accounting

For a fold over a list of formula trees, each cons step combines the head
with the recursively folded tail using at most one new connective. Hence
`gateCount(fold xs) ≤ sum(map gateCount xs) + length xs`. The empty-list
base case has zero gates. This deliberately loose fold estimate also covers
the singleton case and is sufficient for the stated compiler bounds.

For a term of length k, each signed literal contributes at most one NOT
gate and the conjunction fold contributes at most k additional gates, so
the minterm costs at most 2k. Summing over all terms gives at most 2L
literal/minterm gates; the outer OR fold contributes at most r further
gates. The result is 2L+r.

The truth-table specialization uses r≤2^m and L=mr, giving
2L+r≤2m·2^m+2^m=(2m+1)·2^m.

**Replay note:** the first exact-head build failed in the induction that
bounds the sum of term lengths by `terms.length * m`. The issue was
arithmetic normalization of the successor multiplier, not a counterexample
to the bound. A proof-only repair was committed; exact-head replay is
required before marking this increment reproduced.


## Concrete local transition specification increment

The new Lean module `IMIA.PvsNP.SingleTapeLocalTransition` freezes the
semantic local update interface for a deterministic two-way-infinite,
single-tape machine:

- `TMCell` stores a tape symbol and an optional state/head marker.
- `TMAction` stores the next state, written symbol, and one of left/stay/right.
- `TMTransition` is a total deterministic state/symbol transition table.
- `localStepCell` computes the next symbol at the center and the incoming
  head marker from the left, center, or right source cell.
- `stepConfig` applies this three-cell rule at each integer tape position.

Lean theorems establish the three possible head-arrival cases under explicit
single-head local hypotheses, the scanned-symbol write rule, preservation
of unscanned symbols, and that the global update is the declared local rule.

This is a semantic specification of the local dependency window. It does
**not** yet encode finite states/symbols as one-hot Boolean wires, establish
global configuration well-formedness preservation, compile the transition
table into `BoolCircuit`, or prove that a circuit layer equals `stepConfig`.
The total transition table must be instantiated with absorbing halting
states. The `firstHead` priority convention is only semantically faithful
under the one-head invariant; the global uniqueness invariant and its
preservation remain explicit proof obligations.

### Next proof obligations

1. Instantiate finite types `Q` and `Γ` and a concrete transition table.
2. Define one-hot encodings for symbols and optional head/state markers.
3. Prove encoding validity and uniqueness of the head in reachable configurations.
4. Define the Boolean local input/output interface and prove it agrees with
   `localStepCell`.
5. Compile each Boolean output using the truth-table circuit compiler and
   apply the formula-tree gate-count bound at the fixed machine width.
6. Prove the layer circuit computes `stepConfig`, then induct over the
   time layers and establish the uniform generator.

**Status:** local semantic rule formalized; Boolean encoding and circuit
correspondence remain open. D11-R03 remains IN_PROGRESS.


## Finite one-hot tape-cell encoding increment

The new module `IMIA.PvsNP.SingleTapeOneHotEncoding` introduces a finite
wire representation for the semantic `TMCell` type. Each tape symbol in
`Γ` has a Boolean wire, with exactly one active symbol wire. Each state in
`Q` has a Boolean head-marker wire, with at most one active state wire;
a semantic cell with no head has every state wire inactive.

The module defines `EncodedTMCell`, `IsOneHot`, `IsAtMostOneHot`, and
`EncodedTMCell.Valid`. It proves that encoding a semantic cell satisfies
these local invariants, that the semantic symbol activates exactly its
corresponding wire, and that an optional head marker is encoded consistently.

This increment is only the cell-level representation layer. It does not
yet prove a global exactly-one-head configuration invariant, preservation
of that invariant by `stepConfig`, Boolean gate equations for the local
transition, or equivalence between a compiled circuit and the semantic
local update. The finite `Q` and `Γ` typeclass assumptions are explicit;
a concrete machine and its absorbing halting transitions remain to be
instantiated.

**Next:** define the Boolean local input/output interface over the encoded
left/center/right cells, construct its finite truth-table functions, and
prove output-by-output correspondence with `localStepCell`. D11-R03
remains IN_PROGRESS.


## Global one-head invariant representation increment

The new module `IMIA.PvsNP.SingleTapeGlobalHeadInvariant` defines the
semantic predicate `HasExactlyOneHead` over the full integer-indexed tape
and the encoded predicate `EncodedHasExactlyOneHead` over all position/state
head wires. It defines `encodeTMConfig` and proves that the cell encoding
preserves and reflects the global exactly-one-head invariant.

This closes a representation question: a semantic configuration has one
head if and only if its encoded configuration has exactly one active
position/state head wire. It does **not** yet prove that `stepConfig`
preserves this invariant. The transition-preservation theorem remains the
next semantic obligation, before the local Boolean transition is compiled.

The result is not a finite-window theorem and does not itself bound the
circuit construction. D11-R03 remains IN_PROGRESS.
