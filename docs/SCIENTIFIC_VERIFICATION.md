# IMIA 1.7: scientific verification
This initial deterministic verifier compares exact rational literals only.
It returns supported, contradicted, or inconclusive with a rationale.
Unsupported expressions and invalid literals are inconclusive, not false.
The result is not an automatic TECT-X state transition.

evaluate_cases scores caller-supplied reference verdicts and rejects duplicate
claim IDs. An empty suite has no accuracy score. Reference labels must be
independently reviewed; this is not a general scientific correctness metric.

Example: check_equality("claim-1", "1/2", "2/4").
Run the test suite with pytest. Future work includes evidence assessment,
independent review integration, and broader domain-specific verifiers.
