# Milestone 122: theorem correspondence

TheoremCorrespondence records a reviewer decision linking an obligation,
source digest, formal statement, theorem bytes and candidate bytes.
The graph assessment requires a matching accepted record for each reachable
obligation in addition to the artifact and semantic review gates.

## Trust boundary

Records are caller-supplied. The caller must independently establish reviewer
authority and record provenance. Matching a reviewed statement to a digest
does not prove semantic equivalence or that a prover checked the candidate
against that theorem. Execution provenance and formal proof verification
remain separate requirements. No state is promoted; proof validity remains
NOT_ASSESSED.

## Tests

Run `pytest tests/test_theorem_correspondence.py` and the full test suite.
Coverage includes artifact substitution, missing or rejected review, transitive
coverage and preservation of obligation state.
