# IMIA-RH-001 — External artifact intake note

**Date:** 2026-12-26  
**State:** Source identified; metadata reviewed; original artifact not ingested or rebuilt by IMIA.

## Identified source

The original 20 November 2026 Lean release is preserved, without changes to its `lean/` tree, in [tamnd/riemann-lean](https://github.com/tamnd/riemann-lean). IMIA pins the source mirror at commit `54f24d40f22dda515b978dfacfb3164991d30317` rather than relying on a moving branch. The mirror's `SOURCE.md` identifies the original release date, 14 archive parts, reported 239,275,554-byte archive size, per-file hashes, and a verification script.

The repository reports Lean `v4.33.1` and Mathlib commit `0df444a360eaa60ab8c11dca51a86af692955474`. Its `Main.lean` declares `riemannHypothesis : RiemannHypothesis := rhOfAll`. These are source-mirror metadata claims; IMIA has not run the build.

## Important integrity discrepancy

Two published references give different SHA-256 strings for the joined original archive:

- Source mirror `SOURCE.md`: `9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc`
- A published proof exposition: `9631b4f02199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc`

They differ at one hexadecimal character. This is an unresolved provenance discrepancy. IMIA has not downloaded the 239 MB archive or recomputed the digest, and therefore does not choose either value. The per-file manifest and original archive must be checked before any digest is promoted as verified.

## Independent verification leads

The [Hertaspace verification repository](https://github.com/Hertaspace/alpoge-rh-lean-verification), pinned at `71cc44308a0ab2c5505b02a8f4634da02e48426b`, reports a full build, axiom inspection, statement comparison, and checks by multiple kernels. Its README also explains that the comparator process was interrupted, with component checks reported as covered by other tools. The maintainers explicitly state that they checked the formal proof, not the human exposition.

The [Lean FRO / Mathlib Initiative statement](https://leanprover-community.github.io/blog/posts/riemann-hypothesis/) reports full confidence in the proof and statement. These are significant external reports. They are not IMIA reproductions, and they do not constitute a Clay prize award.

## Rights and handling

The source mirror's README says the original Lean release has no license and copyright remains with the author. IMIA will link to and analyze metadata; it will not copy or redistribute the source archive without permission.

## IMIA status

- Exact source mirror and commit identified: yes.
- Original source bytes ingested into IMIA: no.
- Original archive digest independently recomputed: no.
- IMIA clean build: not run.
- IMIA axiom audit: not run.
- IMIA theorem-scope review: not completed.
- IMIA human exposition review: not completed.
- Clay prize award: not recorded.

Machine-readable record: `research/paper1/source-provenance/rh-alpoge-lean-intake.json`.

## Immediate next step

Resolve the archive digest discrepancy using the original archive or an independently authenticated source manifest. Then review the per-file manifest and source-mirror trust report before deciding whether a full build is warranted. The reported full build is resource-intensive (the mirror estimates multiple hours on 64 cores and 20–50 GB for build artifacts), so do not launch it in a constrained CI runner.
