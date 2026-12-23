# M54 — Independent Proof Reproduction & Multi-Verifier Consensus Ω

M54 adds a bounded truth-table semantic cross-check of M53 implication-only
certificates. It uses the M53 formula parser but evaluates entailment separately
from the syntactic inference rules. This is implementation diversity, not
independent external reproduction.

## Outcomes

- CROSS_CHECKED: M53 checked the certificate and exhaustive truth-table evaluation
  found the goal entailed by the declared premises.
- DISAGREEMENT: M53 checked the certificate but the semantic checker found a
  counterexample. Block promotion and investigate.
- INCONCLUSIVE: atom budget exceeded; no positive consensus.
- NOT_ACCEPTED: other combinations, including invalid or incomplete certificates.

The semantic checker enumerates at most 2^max_atoms assignments (default 12,
maximum 16). It returns a counterexample when one is found. Entailment can be
vacuous when premises are inconsistent; it does not establish premise truth.

## Reproduction boundary

No independent party, external prover, or signed attestation is invoked.
CROSS_CHECKED is not independently reproduced, and is not a proof of any
Millennium Problem. The parser and runtime are shared, so common-mode errors
remain possible. Preserve the exact input, certificate, checker revision,
budget and result for any subsequent independent reproduction. Promotion to
independently reproduced requires separately obtained evidence and review.

## Run

`python -m pytest tests/test_m53_proof_kernel.py tests/test_m54_consensus.py`

CI and independent reproduction must be confirmed separately. Tests cover
agreement, counterexamples, missing certificates, budget limits and invalid input.
