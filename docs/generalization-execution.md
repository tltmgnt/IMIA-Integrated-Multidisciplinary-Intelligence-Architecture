# Universal polynomial execution evidence

Use `execute(certificate, artifact, database)` from
`imia.generalization_execution` after generating the artifact with
`imia.lean_generalization.export`. The runner regenerates the source before
execution, queries the Lean version, runs Lean, and records the result in SQLite.
`acceptance` checks the latest recorded result for the exact artifact and
certificate; missing, failed, timed-out and erroneous runs do not pass.

The scope is integer Horner evaluation of the given coefficient lists.
This is not a solution of a Millennium Prize Problem. Local Lean and the
database are trusted; hashes detect accidental corruption, not malicious
rewriting. This is not a signed attestation or integration with the
transactional discharge registry. A subsequent failed run supersedes success.
Tests mock the subprocess boundary; run the Lean-specific exporter test with
the pinned toolchain for actual Lean validation.
