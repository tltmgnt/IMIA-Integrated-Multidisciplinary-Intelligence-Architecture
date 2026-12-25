# IMIA Open-Ended Six-Campaign Cycle — Partial Research Execution Record

Cycle: imia-six-campaign-open-ended-2026-12-25  
Policy: [Open-Ended Mathematical Research Policy v2](../../../docs/OPEN_ENDED_MATHEMATICAL_RESEARCH_POLICY_V2.md)  
Request: [Cycle request and public-claim audit](../../cycle_requests/2026-12-25-open-ended-six-campaign-cycle.json)  
Source repository baseline: b28f832299714beea80e7b7449b95c34a9ed6042

## Status

PARTIAL_RESEARCH_EXECUTED_AWAITING_REVIEW_AND_EXACT_HEAD_CI. Six campaigns have now received retained auxiliary mathematical results, but the unrestricted research cycle is not complete: no target proof obligation has been discharged and no independent reproduction or expert review has been accepted.

The six dossiers record exact target scope, recent public claims, checkable artifacts, materially distinct routes, and unresolved obligations. They do not claim that any target has been solved by IMIA.

## Work completed

- Inspected the live IMIA repository, six campaign records, proof obligations, and reproduction packets.
- Registered mandatory open-ended policy v2 and a new cycle request.
- Audited official Clay target statements for all six campaigns.
- Located and inspected public proof/claim artifacts for RH, Navier–Stokes, BSD, and Yang–Mills.
- Distinguished BSD rank equality from the refined leading-coefficient formula.
- Distinguished Yang–Mills continuum existence from the still-unproved positive mass gap.
- Distinguished VP versus VNP from Boolean P versus NP.
- Recorded cross-problem hypotheses without asserting unproved reductions.

## Assurance boundary

No claim is promoted to ACCEPTED. External formal-verification reports are provenance, not IMIA independent reproduction. Repository CI is reported separately from mathematical proof status. The historical execution audit records six official-source byte checks and six blocked dossiers before the six canonical workspaces were initialized. Six new partial-result artifacts have since been retained and registered in the six mathematical evidence files. These are auxiliary theorems/special cases only; zero unrestricted target obligations are discharged, and zero independent reproduction receipts or expert reviews are accepted. The new exact-head audit workflow is pending.

## Dossiers

- [Riemann Hypothesis](riemann-hypothesis.md)
- [Navier–Stokes](navier-stokes.md)
- [Yang–Mills](yang-mills.md)
- [Hodge Conjecture](hodge.md)
- [Birch and Swinnerton-Dyer](bsd.md)
- [P versus NP](p-vs-np.md)
- [Cross-problem discovery](cross-problem-discovery.md)
- [Unresolved obligations](unresolved-obligations.md)
- [Evidence manifest](evidence-manifest.json)
- [Executed provenance audit and exact blockers](execution-audit.json)
- [Machine-readable initial results](results.json)


## ResearchOS execution artifact

The M51 ResearchOS assurance job completed successfully on commit 6a6e2329b99a18692601732cc7cac5ac5e80a318 (workflow run 51836403958). It produced artifact m51-researchos-dossiers, artifact ID 17867049388, SHA-256 341ae7fab48cda88d6dea08591a11f23c4dcc14b2480aa29570e53669c6978c0.

The artifact contains six populated DOMAIN_FAITHFUL_BOUNDED models, six separate smoke probes, and six same-runtime replay records. All six model executions passed their declared bounded checks. The artifact manifest's eight JSON hashes were independently recomputed and all eight matched.

The run reports zero formal verifications, zero independent reproductions, zero expert reviews, and zero accepted dossiers. Overall ResearchOS assurance is BLOCKED. Same-runtime replay is repeatability evidence, not independent reproduction. The six bounded models do not prove or refute any unrestricted target.


## New partial mathematical results (2026-12-25)

Each campaign now has a retained, digest-registered mathematical note under `research/paper1/evidence/partial-results/`:

| Campaign | Retained result | Boundary |
|---|---|---|
| RH | Functional-equation and conjugation symmetry of completed-ξ zeros | Symmetry does not exclude off-critical-line zero orbits. |
| Navier–Stokes | Unforced smooth-solution energy identity | Does not control a scale-critical norm or prove global regularity/breakdown. |
| Yang–Mills | Positivity and finiteness of a finite-lattice Wilson partition integral | No continuum limit, reconstructed theory, or positive continuum mass gap. |
| Hodge | Lefschetz (1,1) codimension-one case | Does not address codimension at least two. |
| BSD | Analytic-rank-zero and analytic-rank-one special cases | Does not establish arbitrary-rank equality or the refined leading-term formula. |
| P versus NP | Cook–Levin equivalence of P=NP with SAT in P | Supplies no polynomial SAT algorithm or superpolynomial lower bound. |

All six evidence registers reference the retained file and SHA-256. The audit classification is `ARGUMENTS_SUBMITTED_REQUIRES_REVIEW`; all original target proof obligations remain OPEN. These notes require expert checking and do not constitute a proof of any Millennium target.

## Current official claim context

CMI's 23 December 2026 update describes the 20 November RH proof announcement and the 19 December BSD proposed solution with formal verification, while emphasizing that rigorous human understanding remains to be established. CMI also continues to monitor the Navier–Stokes settlement claims. This is not an award or a final CMI acceptance determination. Source: https://www.claymath.org/year_type/2026/

## Latest repository validation

After registering the six partial results, exact-head workflows were queued for commit `b18dc4545c2bccbfccc1872158eb5a7e6e2188ba`, including Millennium replay, packet integrity, M51 ResearchOS, Real Lean replay, and CI. Their final conclusions are not yet confirmed in this record. Do not infer success from queue status.


## Updated external claim audit — 25 December 2026

The pinned audit is recorded in [external-claim-audit-2026-12-25.md](external-claim-audit-2026-12-25.md). It supersedes the earlier generic descriptions of public claims and records the actual scope and assurance evidence.

| Campaign | Updated external status | IMIA status |
|---|---|---|
| RH | Lean FRO/Mathlib certified formal proof; Waterloo reports independent compact-proof checks; human reconstruction remains ongoing | Not independently replayed by IMIA |
| Navier–Stokes | Public Lean formalization of Fefferman alternatives C and D; repository metadata is self-assessed | External build/Comparator and PDE specialist review remain |
| Yang–Mills | Scoped continuum QFT construction positively assessed by working group | Positive physical mass gap remains open |
| Hodge | Rational Hodge conjecture claimed for complex CM abelian varieties in all dimensions/codimensions; Milne provides mathematical context | General smooth-projective target remains open; IMIA replay outstanding |
| BSD | Weak rank equality for all elliptic curves over Q; Sutherland reports 48/48 isolated-machine checks, repeated 24 December | Human understanding ongoing; refined leading-coefficient formula open |
| P versus NP | Arithmetic VP ⊊ VNP separation formalized over every field | Boolean P versus NP remains open |

The earlier six auxiliary notes remain valid. A new related VP/VNP note has also been retained. These results do not make IMIA the independent reproducer: no external Lean repository has been clean-room replayed by IMIA in this cycle.

See [external claim audit](external-claim-audit-2026-12-25.md) and [updated machine-readable results](results.json).


## Independent reproduction packets

All six reproduction requests have been refreshed with pinned external repositories, exact commit identifiers, artifact paths, reproduction commands where available, external-check status, and campaign-specific target boundaries:

- `research/paper1/reproduction-requests/riemann-hypothesis.json`
- `research/paper1/reproduction-requests/navier-stokes.json`
- `research/paper1/reproduction-requests/yang-mills-mass-gap.json`
- `research/paper1/reproduction-requests/hodge-conjecture.json`
- `research/paper1/reproduction-requests/birch-swinnerton-dyer.json`
- `research/paper1/reproduction-requests/p-vs-np.json`

Each remains `AWAITING_INDEPENDENT_REVIEWER`. Public external verification is not counted as an IMIA reproduction receipt.

Related arithmetic-complexity result: [VP versus VNP note](../../paper1/evidence/partial-results/vp-vnp-related-result.md). It is not a Boolean P-versus-NP result.

## Latest validation snapshot

The exact PR head `5681da57da060e8c819cb6960b20665c2ae2f435` had eight workflows queued (Canonical polynomial coefficients, Lean identity obligation, M51 ResearchOS, Paper 1 packet integrity, M51 equivalence, Real Lean replay, CI, and polynomial representation equivalence). No conclusion was available. The subsequent evidence-lineage update requires a new exact-head validation.
