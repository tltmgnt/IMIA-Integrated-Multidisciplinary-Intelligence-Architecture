# IMIA Milestone 222 — Discovery Quality Assurance and Researcher Feedback

## Purpose
This hardening layer raises the evidentiary quality of Milestone 221 hypotheses. Human reviewers explicitly assess novelty against prior artifacts, mathematical coherence, falsifiability, counterexample exposure, causal support, temporal change, and the next decision.

## Five quality gates
1. Novelty comparison: DISTINCT_CANDIDATE, RESTATEMENT, or UNKNOWN. A distinct-candidate decision requires prior-art references and a stated comparison method. Unknown novelty and restatements cannot pass the experiment gate. This is a recorded human assessment, not automated literature-wide novelty detection.
2. Mathematical coherence: reviewer-supplied ordinal score from 0–5. Scores below 3 cannot pass. This is not a formal proof checker.
3. Falsifiability: accepted-for-test reviews include a falsifiable prediction and counterexample-search protocol.
4. Causal transfer: SUPPORTED_RELATION requires evidence references; ANALOGY_ONLY and REJECTED cannot pass. NOT_APPLICABLE is available where no cross-problem causal claim is made. References are not independently authenticated.
5. Researcher feedback and temporal lineage: reviewer reference, rationale, decision (ACCEPT_FOR_TEST, REVISE, REJECT, DEFER), current/previous temporal phase, and optional parent-review digest are retained. Reviews bind to the exact Milestone 221 portfolio digest.

## Prioritization
A deterministic 0–100 rubric orders reviewed directions: coherence (25), novelty (25), falsifiability (20), causal grounding (15), and evidence/contradiction handling (15). It is a transparent prioritization heuristic—not probability, proof, objective novelty, or global optimality. Ties are broken by hypothesis ID. Missing reviews remain pending.

## Block and unblock
The test gate blocks unknown or restated novelty, non-falsifiable candidates, missing counterexample protocols, low coherence, and unsupported causal claims. Remediation includes prior-art comparison, sharper predictions, counterexample protocols, and causal evidence. A later review can pass only with complete required fields and the correct source digest. Reviewer identity and evidence references are not authenticated by this module.

## Scientific boundaries
- No comprehensive literature search, proof of novelty, mathematical correctness verification, experiment execution, or evidence authentication.
- Human assessments are recorded inputs, not independently certified facts.
- Proof state remains NOT_VERIFIED; theorem resolution remains NOT_ASSESSED; claim_state_mutated=False.
- Accepted for testing means eligible for a separate preregistered experiment, not a supported theorem or accepted proof.

## Test scope
Sixteen synthetic tests cover novelty, coherence, falsifiability, counterexample protocol, causal support, researcher decisions, pending reviews, digest binding, deterministic ranking, tamper detection, and proof-state isolation. Test authorship does not imply execution; CI status is reported separately.
