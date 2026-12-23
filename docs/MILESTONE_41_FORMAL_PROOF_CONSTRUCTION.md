# Milestone 41 — Autonomous Formal Proof Construction & Lean Artifact Generation Ω

## Objective

Turn a Milestone 40 candidate lemma into a reproducible Lean source artifact,
bind it to a reviewer-approved formal specification, and pass it through the
existing IMIA reviewed Lean execution pathway.

## Pipeline

1. Ingest candidate identity, problem ID, natural-language statement, and proof strategy.
2. Receive a formal Lean proposition and proof term from an upstream researcher or proof-generation agent.
3. Assemble deterministic Lean source with restricted imports.
4. Bind source path, theorem name, exact proposition, and SHA-256 source digest to a reviewed specification manifest.
5. Write the artifact without overwriting existing files.
6. Invoke `imia.lean_sublemma_runner.verify_sublemma` with the reviewed manifest.
7. Preserve compiler status, axiom report, reviewer metadata, source digest, and evidence digest.

## API

```python
from imia.formal_proof_construction import construct_and_verify_candidate

result = construct_and_verify_candidate(
    candidate=candidate_record,
    theorem_name="IMIA.lemma001",
    lean_proposition="forall n : Nat, n + 0 = n",
    proof_term="by intro n; simp",
    reviewed_specification=reviewed_manifest,
    project_dir="formal/lean",
    artifact_relative_path="IMIA/Lemma001.lean",
)
```

The reviewed manifest must use the existing
`imia.reviewed-lean-specification.v1` schema and include the exact proposition,
theorem name, source path/hash, reviewer, timestamp, and statement/source
correspondence attestation.

## Result semantics

- `LEAN_ACCEPTED`: the configured Lean runner returned successful compilation
  for the exact source bytes bound by the reviewed manifest.
- `LEAN_REJECTED`, `TIMEOUT`, or runner errors: retain the failure evidence;
  do not promote the candidate.
- The result is a check of the encoded Lean declaration, not proof that the
  formal proposition faithfully represents the natural-language candidate or
  the official Millennium Problem.

## Safety and trust boundaries

- This milestone assembles supplied proof terms; it does not synthesize them.
- Imports are restricted to Lean, Std, and Mathlib roots.
- The source artifact is written under the Lean project, path traversal is
  rejected, and existing artifacts are never overwritten.
- The existing runner rejects `sorry`, `admit`, and `axiom` tokens and emits
  an axiom report. This token scan is not a complete Lean syntax/security audit.
- The existing Lean runner uses a local `lake env lean` subprocess and is not
  sandboxed. Execute only reviewed source in a controlled environment.
- Reviewer attestations are declarations, not cryptographic identity proof.
- No ProofRegistry mutation, TECT-X promotion, independent reproduction, or
  Millennium Problem solution claim occurs.

## Tests authored

Fourteen focused tests cover deterministic source assembly, identifier/import
validation, empty inputs, proof escape rejection, reviewed-manifest binding,
successful and failed runner outcomes, source digest mismatch, overwrite
protection, path traversal, proposition mismatch, source path mismatch, and
evidence digest generation. Test authorship does not imply execution.
