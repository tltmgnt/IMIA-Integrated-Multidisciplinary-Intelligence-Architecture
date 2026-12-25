# Six Millennium Problem Workspaces, Candidate Arguments, and Reproduction Requests

This directory set initializes a separate persistent workspace and research candidate for each campaign. It does **not** claim that any Millennium problem has been solved.

## Campaign map

| Problem | Workspace | Candidate | Independent reproduction request |
| Riemann Hypothesis | [workspace](../../workspaces/millennium/riemann-hypothesis.json) | [candidate](candidates/riemann-hypothesis.json) | [request](reproduction-requests/riemann-hypothesis.json) |
| P versus NP | [workspace](../../workspaces/millennium/p-vs-np.json) | [candidate](candidates/p-vs-np.json) | [request](reproduction-requests/p-vs-np.json) |
| Navier–Stokes Existence and Smoothness | [workspace](../../workspaces/millennium/navier-stokes.json) | [candidate](candidates/navier-stokes.json) | [request](reproduction-requests/navier-stokes.json) |
| Yang–Mills Existence and Mass Gap | [workspace](../../workspaces/millennium/yang-mills-mass-gap.json) | [candidate](candidates/yang-mills-mass-gap.json) | [request](reproduction-requests/yang-mills-mass-gap.json) |
| Birch and Swinnerton-Dyer Conjecture | [workspace](../../workspaces/millennium/birch-swinnerton-dyer.json) | [candidate](candidates/birch-swinnerton-dyer.json) | [request](reproduction-requests/birch-swinnerton-dyer.json) |
| Hodge Conjecture | [workspace](../../workspaces/millennium/hodge-conjecture.json) | [candidate](candidates/hodge-conjecture.json) | [request](reproduction-requests/hodge-conjecture.json) |

## Status semantics

- Workspaces are initialized JSON records using the existing researcher-workspace schema. They hold one unrestricted research question and one project per problem.
- Candidate records are explicitly marked `RESEARCH_HYPOTHESIS_NOT_PROOF`. They describe a route, gap, falsifiers, and acceptance requirements; they are not candidate solutions or theorem claims.
- Reproduction requests are marked `AWAITING_INDEPENDENT_REVIEWER`. They are requests/templates, **not reproduction receipts**.
- Existing `research/paper1/evidence/*.json` registers remain authoritative for submitted mathematical evidence. No argument is submitted by these scaffold files.
- No bounded computations were used or accepted as proof evidence.

## Promotion gate

A campaign cannot advance to `INDEPENDENTLY_REPRODUCED` until a named external reviewer has completed a full or explicitly scoped reconstruction, supplied the actual artifact and digest, disclosed conflicts, and passed the repository's independent-reproduction and proof-review gates. Identity and organizational independence require external confirmation; repository metadata alone cannot establish them.

## Reviewer protocol

For each problem, start from the exact official statement and the candidate's linked research programme. Reconstruct the full argument independently, document all hypotheses and dependencies, and report any mismatch. A replay of the original implementation is not independent mathematical reproduction. Partial work must remain labelled partial.

## Current truth

All six candidate arguments are research hypotheses. All six independent reproduction requests are awaiting reviewers. No complete proof, independent reproduction, or Millennium solution is claimed.
