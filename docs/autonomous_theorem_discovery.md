# Autonomous Theorem-Discovery Evaluation

## Scope

Milestone 177 evaluates proposed lemma, conjecture, definition, reduction, and invariant candidates against registered proof obligations. Candidate text is supplied by an upstream generator; this module is an evaluator and does not autonomously invent mathematical content.

## Candidate provenance

Every proposal binds the open Millennium problem, candidate ID, proof-obligation references, statement ID/version/digest, source digest, generator identifier, and derivation rationale. Proposal digests detect changes to the submitted record. They do not authenticate the generator or establish that the derivation is mathematically valid.

## Evaluation dimensions

- **Corpus-scoped novelty:** records the corpus identifier and digest, search method, number of records searched, matches, and coverage limitations. A no-match result means only potentially novel within that declared corpus, never globally novel.
- **Evidence:** accepts supporting, contradicting, neutral, and inconclusive observations bound to the candidate with evidence digests and reproducibility labels.
- **Counterexample analysis:** distinguishes not run, no counterexample found, counterexample found, inconclusive, and failed. A found or unresolved counterexample blocks progression.
- **Research signal:** computes a transparent bounded heuristic from corpus-scoped novelty, obligation coverage, uncertainty reduction, reproducible support, and contradiction penalty.
- **Recommendation:** may recommend gathering evidence, revising/rejecting, holding for review, or eligibility for formalization review.

## Decision semantics

ELIGIBLE_FOR_FORMALIZATION_REVIEW is a routing recommendation only. It is not formal verification, proof acceptance, or theorem resolution. Reproducible supporting evidence is necessary for that recommendation; contradictions, unresolved counterexamples, and incomplete counterexample analysis block it.

## Limitations

- The module does not call a language model or generate candidates.
- Corpus searches, evidence observations, reproducibility labels, and counterexample assessments are supplied by callers.
- It does not inspect evidence bytes, independently rerun experiments, establish global novelty, or validate mathematical semantics.
- It does not create Lean code, invoke a Lean kernel, or authenticate reviewers or generators.
- Its score is a research-prioritization heuristic, not a probability of truth or solution.
- It preserves proof_validity=NOT_VERIFIED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests

Synthetic tests cover proposal binding and digest integrity, required proof-obligation links, stale statement rejection, corpus-scoped novelty, matches and empty corpus handling, contradictory and unreproduced evidence, counterexample outcomes, duplicate evidence, formalization routing, and proof-state safeguards.
