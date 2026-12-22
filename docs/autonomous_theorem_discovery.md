# Autonomous Theorem-Discovery Evaluation

## Scope
Milestone 177 evaluates proposed lemma, conjecture, definition, reduction, and invariant candidates against registered proof obligations. Candidate text is supplied by an upstream generator; this module evaluates proposals and does not autonomously invent mathematical content.

## Candidate provenance
Each proposal binds the open Millennium problem, candidate ID, proof-obligation references, statement ID/version/digest, source digest, generator identifier, and derivation rationale. Proposal digests detect changes to submitted records; they do not authenticate the generator or establish mathematical validity.

## Evaluation dimensions
- **Corpus-scoped novelty:** records corpus identifier and digest, search method, record count, matches, and coverage limitations. No match means potentially novel only within that corpus, never globally novel.
- **Evidence:** records supporting, contradicting, neutral, and inconclusive observations with evidence digests and reproducibility labels.
- **Counterexample analysis:** distinguishes not run, no counterexample found, found, inconclusive, and failed. Found or unresolved counterexamples block progression.
- **Research signal:** bounded heuristic from corpus-scoped novelty, obligation coverage, uncertainty reduction, reproducible support, and contradiction penalty.
- **Recommendation:** gather evidence, revise/reject, hold for review, or eligible for formalization review.

## Decision semantics
ELIGIBLE_FOR_FORMALIZATION_REVIEW is a routing recommendation only. It is not formal verification, proof acceptance, or theorem resolution. Reproducible supporting evidence is required; contradictions, unresolved counterexamples, and incomplete counterexample analysis block it.

## Limitations
- The module does not call a language model or generate candidates.
- Corpus searches, evidence observations, reproducibility labels, and counterexample assessments are caller supplied.
- It does not inspect evidence bytes, independently rerun experiments, establish global novelty, validate mathematical semantics, create Lean code, invoke a Lean kernel, or authenticate reviewers or generators.
- The score is a prioritization heuristic, not a probability of truth or solution.
- Outputs preserve proof_validity=NOT_VERIFIED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests
Synthetic tests cover proposal binding and digest integrity, proof-obligation links, stale statement rejection, corpus-scoped novelty, matches and empty corpus handling, contradictory and unreproduced evidence, counterexample outcomes, duplicate evidence, formalization routing, and proof-state safeguards.
