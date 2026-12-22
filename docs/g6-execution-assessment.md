# G6 execution assessment

`assess_execution` compares declared candidate, theorem and result digests
with caller-provided expectations and checks the declared assumption closure
against a caller-provided trusted set. It reports inconsistencies and reachable
assumptions. A successful outcome is metadata consistency only.

The result always reports NOT_ASSESSED for proof validity. This module does not
execute Lean, authenticate statements, establish independent provenance, or
prove the theorem. Callers must independently establish the provenance of
inputs and expectations. It does not replace the existing replay or attestation
policy. Unreachable assumptions are not evidence of a proof.

Run the repository test suite, including tests/test_execution_assessment.py.
