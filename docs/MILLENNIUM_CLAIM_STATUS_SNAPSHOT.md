# Clay Millennium Problem Status Snapshot

**Snapshot date:** 2026-12-26  
**Authority:** Clay Mathematics Institute (CMI)  
**Primary source:** [CMI Millennium Prize Problems Update, 23 December 2026](https://www.claymath.org/news/millennium-prize-problems-update-2/)

This is a dated research-routing record, not an independent mathematical assessment, proof validation, or prize decision. It distinguishes public proof announcements from CMI acceptance and prize status.

## Developments explicitly identified by CMI

### Riemann Hypothesis

CMI's 23 December update describes Levent Alpöge's 20 November announcement that a proof had been found and formally verified as historically significant. CMI says the journey toward rigorous human understanding remains arduous and that it will monitor the process.

- Announcement date: 2026-11-20.
- Formal-verification context: the Lean and Mathlib communities published a statement on 2026-11-21 reporting confidence in the formal proof and its encoded statement.
- IMIA routing: **PROOF-ANNOUNCEMENT-UNDER-CMI-MONITORING**.
- Not implied: Clay acceptance, broad human understanding, prize eligibility, or prize award.

Sources:
- [CMI update, 23 December 2026](https://www.claymath.org/news/millennium-prize-problems-update-2/)
- [Lean community: Lean verification of the Riemann Hypothesis](https://leanprover-community.github.io/blog/posts/2026-11-21-lean-verification-of-riemann-hypothesis/)

### Birch and Swinnerton-Dyer Conjecture

CMI's 23 December update reports the release on 19 December of a document proposing a solution accompanied by formal verification. CMI says it will follow the effort to establish rigorous human understanding.

- Document release date: 2026-12-19.
- IMIA routing: **SOLUTION-PROPOSAL-UNDER-CMI-MONITORING**.
- Artifact intake still required: exact manuscript version, authorship and provenance, precise theorem scope, Lean source, toolchain, imported axioms, build transcript, independent review, and reproduction evidence.
- Do not infer that the complete official prize problem is solved from a headline, summary, or formalized subclaim. Compare the manuscript theorem against the exact official Clay formulation, including all required clauses.

Source:
- [CMI update, 23 December 2026](https://www.claymath.org/news/millennium-prize-problems-update-2/)

### Navier–Stokes Existence and Smoothness

CMI's 11 September statement described an announcement that the problem had apparently been settled and said the work should be analysed and interrogated. The 23 December update says CMI is monitoring the evolution of the resulting understanding.

- IMIA routing: **SOLUTION-ANNOUNCEMENT-UNDER-CMI-MONITORING**.
- Required review: freeze the exact official alternatives and hypotheses; compare the claimed result with the complete problem statement; inspect the proof's treatment of domain, forcing, initial data, regularity, and any construction-specific conditions; reproduce formal and analytic arguments independently.

Sources:
- [CMI Navier–Stokes announcement, 11 September 2026](https://www.claymath.org/news/navier-stokes-announcement/)
- [CMI update, 23 December 2026](https://www.claymath.org/news/millennium-prize-problems-update-2/)

## Other three research tracks

CMI's 23 December update does not announce a proposed resolution for the following tracks. Continue ordinary research routing, while rechecking the current official pages before each campaign:

- Yang–Mills Existence and Mass Gap
- Hodge Conjecture
- P versus NP

This absence from the update is not an independent proof that no new work exists.

## Required status dimensions

Do not compress these distinct questions into one Boolean `solved` field:

| Dimension | Allowed interpretation |
|---|---|
| Official CMI page label | Exact label and date observed on the relevant CMI page |
| Public claim status | No claim located / announcement / manuscript proposal / withdrawn |
| Formal verification | Not supplied / partial / reported / independently reproduced |
| Statement fidelity | Not assessed / mismatch / human-reviewed match |
| Mathematical review | Not started / in progress / concerns found / independently supported |
| Human understanding and acceptance | Not established / developing / broad acceptance |
| CMI prize status | Not awarded / awarded, with source and date |

## Engineering and publication policy

1. Preserve the exact official Clay statement, source URL, retrieval date, and a content digest where the source artifact can be archived lawfully.
2. Preserve each claimed manuscript and formalization as a versioned artifact. Never silently replace an earlier version.
3. Record authorship, AI contribution disclosures where available, provenance, toolchain, dependencies, imported axioms, build logs, and independent reproduction separately.
4. Compare the exact theorem encoded in Lean with the exact official problem statement. Kernel acceptance alone does not establish statement fidelity.
5. Require domain-expert review of the mathematical argument and its explanatory accessibility.
6. Never auto-promote a claim to a solved state or prize-awarded state from an announcement, preprint, formal-check badge, or software test.
7. Treat Clay's prize evaluation and the mathematical community's understanding as separate governance dimensions.

CMI states that its prize rules remain valid and emphasizes correctness and broad acceptance flowing from understanding. IMIA therefore keeps `solution_claim=false` and `prize_awarded=false` unless a separately governed, source-backed review authorizes a change.

## IMIA interpretation

The three announcement tracks should now prioritize proof intake, theorem-scope comparison, dependency auditing, formal artifact reproduction, adversarial review, independent mathematical exposition, and publication-quality explanation. They should not be routed as if no candidate proof exists. The other three tracks remain active discovery programs.

This snapshot is a dated record and must be refreshed before it is used as a current-status claim in a paper, proposal, or public presentation.
