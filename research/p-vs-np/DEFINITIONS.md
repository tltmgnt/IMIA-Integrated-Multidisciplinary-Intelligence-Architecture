# Definitions and Quantifier Discipline

A language is a set L of finite binary strings. Let |x| be input length.

P contains languages decided by a deterministic Turing machine in time c(|x|+1)^k for fixed constants c,k and every input x.

NP contains languages for which there is a deterministic polynomial-time verifier V and polynomial witness bound p such that, for every x:

x is in L iff there exists y with |y| <= p(|x|) and V(x,y)=1.

SAT asks whether a Boolean formula has a satisfying assignment. An assignment is a polynomial-size certificate, so SAT is in NP. SAT is NP-complete under polynomial-time many-one reductions. Hence P=NP iff SAT is decidable in deterministic polynomial time.

## Positive resolution obligation

A P=NP proof must provide one deterministic algorithm deciding SAT on every input, prove correctness, and prove a polynomial worst-case runtime bound.

## Separation obligation

A P!=NP proof must establish that some language in NP is not in P, with quantifiers covering every deterministic polynomial-time algorithm in the relevant standard model. A lower bound for a restricted circuit class, proof system, formula family, or nonuniform model is not automatically a general separation.

## Reduction discipline

A polynomial-time many-one reduction f from L to K must be polynomial-time computable and satisfy x in L iff f(x) in K for every x. A proposed structural invariant must be analyzed under the reductions relevant to its claimed consequence.

## Evidence taxonomy

- Theorem: complete mathematical proof.
- Formal theorem: kernel-checked proof of a faithful formal statement.
- Conditional theorem: valid under explicit assumptions.
- Computational observation: finite dataset or bounded search.
- Conjecture: unproved proposal.
- Software test: implementation evidence, not a complexity theorem.

Every claim records model, encoding, input-size measure, quantifiers, reductions, uniformity, resource bounds, assumptions, proof dependencies, counterexamples, and formal statement identifier.