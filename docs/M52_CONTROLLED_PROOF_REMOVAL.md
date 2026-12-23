# M52 — Controlled Proof-Removal Execution & Evidence Dossier Ω

M52 executes a reviewed baseline and separately reviewed candidate variants
through the existing M46 Lean verifier. Each job has its own source artifact
and reviewed specification. Before execution, M52 requires the same declared
Lean theorem identifier and exact proposition string across baseline and
variants.

## Evidence produced

The JSON-compatible dossier records source SHA-256 digests, the supplied
environment manifest and its digest, per-variant status, the target lemma
label, execution output, and a dossier digest. Outcomes distinguish accepted
Lean declarations, Lean rejection, timeout, invalid input, and unrecognized
runner results.

## Assurance boundaries

- A matching manifest proposition is not a proof that elaborated Lean types
  are definitionally equal or propositionally equivalent.
- A variant label is a reviewer declaration; this milestone does not prove
  that only that lemma was removed from the dependency structure.
- A Lean rejection is not evidence of logical necessity.
- Accepted results remain review-required and do not promote mathematical
  claims or mutate the proof registry.
- Hashes provide content-integrity checks, not reviewer identity or trusted
  execution attestation.
- The existing Lean runner is not sandboxed. Only trusted reviewed source
  should be executed.

M52 is an execution and evidence-collection layer, not an automated theorem
necessity prover.
