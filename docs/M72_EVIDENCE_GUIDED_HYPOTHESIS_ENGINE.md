# M72 — Evidence-Guided Hypothesis Engine Ω

## Purpose

M72 adds a persistent hypothesis-development engine. It makes assumptions,
predictions, falsification criteria, evidence polarity, provenance references,
experiment proposals, outcomes, and research-priority decisions explicit.

## API

- `EvidenceGuidedHypothesisEngine(database_path)`
- `create_hypothesis(hypothesis_id, statement, assumptions, predictions, falsification_criteria, parent_id=None)`
- `add_evidence(evidence_id, hypothesis_id, polarity, description, quality, provenance_refs, limitations="")`
- `propose_experiment(experiment_id, hypothesis_id, description, expected_information_gain, relevance, estimated_cost, uncertainty)`
- `record_experiment(experiment_id, outcome, result_ref)`
- `challenge(hypothesis_id, challenge_ref, finding)`
- `refine_hypothesis(parent_id, hypothesis_id, statement, assumptions, predictions, falsification_criteria)`
- `rank_hypotheses(weights=None)`
- `select_experiment(hypothesis_id=None)`
- `evidence(hypothesis_id)`, `get_hypothesis(hypothesis_id)`, `history()`, `verify()`

## Assurance semantics

Evidence polarity is SUPPORTS, CONTRADICTS, or NEUTRAL. Evidence quality and
provenance references are caller-supplied metadata; they are not authenticated
by M72. Experiment outcomes and estimated information gain are also supplied
by the caller. Contradictory evidence is retained rather than overwritten.

Priority scores rank research effort. They are not calibrated probabilities,
truth scores, proof certificates, or TECT authorization. The default novelty
term is an explicit neutral prior, not a novelty finding. Experiment selection
uses caller-estimated expected information gain, relevance, uncertainty, and
cost; actual execution and independent reproduction are later stages.

The SQLite event log is append-only under normal SQL operations and hash-linked.
It is tamper-evident against limited alteration, not secure against a privileged
attacker rewriting the database and recomputing the entire chain. No trusted
timestamp, cryptographic identity, or external evidence authentication is
claimed.

## Tests

Nine focused regression tests are included. CI results determine whether the
implementation is validated in the target repository environment.
