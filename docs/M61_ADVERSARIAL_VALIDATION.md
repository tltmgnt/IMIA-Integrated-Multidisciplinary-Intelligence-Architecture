# M61 — Independent Reproduction & Adversarial Validation Ω

## Purpose
M61 runs explicit challenge fixtures through multiple caller-supplied
implementations and execution environments. It compares every output to a
challenge-specific expected digest, records discrepancies and failures, and
can link experiment/output nodes into M59 provenance.

## API
`AdversarialValidationEngine(path).validate(claim_id, manifest, implementations, challenges)`

Each implementation declares an implementation ID, environment ID, and
executor with contract `executor(input_bytes, manifest) -> bytes`. Each
challenge supplies a unique ID, category, rationale, exact input bytes, and
expected output digest. Expected outputs must be defined by the experiment
designer; M61 does not invent expected scientific behavior.

## Decision states
- `ADVERSARIAL_FAILURE`: any execution fails, output mismatches, or
  implementations disagree.
- `MATCHED_NOT_INDEPENDENT`: all challenges match, but declared implementation
  and environment diversity is insufficient.
- `CHALLENGES_PASSED_CANDIDATE`: all declared challenges match across at least
  two declared implementation IDs and environment IDs.

Only the final state recommends independent human review. None of these states
updates M57/M58 claim status or establishes scientific truth.

## Limitations
Implementation and environment identifiers are caller-provided labels, not
authenticated identities or proof of independent execution. A challenge set
can be incomplete or encode incorrect expected outputs. Passing all supplied
challenges is not proof of correctness, robustness, or generalization.
