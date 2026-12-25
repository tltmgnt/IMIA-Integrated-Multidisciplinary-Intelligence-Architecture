# W27.46 — Independent mathematical statement-review recruitment packet

**Purpose:** operationalize Issue #747 without manufacturing reviewers, endorsements, or review outcomes.

## Status and boundary

This packet prepares a repeatable external-review request for the six frozen target statements. It does not claim that any invitation has been sent, any reviewer has been identified, or any human review has occurred. The first-pass transcription/scope audit is not independent review.

The six statement records remain pending independent human countersignature until a qualified reviewer completes the existing form at `review/independent-review-template.md`. Reviewers must not be the transcription author or the person who prepared the first-pass audit.

## Target-specific reviewer profiles

| Campaign | Target | Relevant expertise to request | Main fidelity hazards |
|---|---|---|---|
| P1-RH | Riemann Hypothesis | Analytic number theory; zeta and L-functions; complex analysis | Universal quantifier over all nontrivial zeros; trivial-zero exclusion; completed-ξ equivalent formulation |
| P1-PNP | P versus NP | Computational complexity; Turing-machine models; reductions | Uniform deterministic/nondeterministic polynomial-time definitions; verifier quantifiers; no substitution of nonuniform circuit claims |
| P1-NS | Navier–Stokes | Three-dimensional incompressible PDE; weak/strong solutions; regularity | Exact alternatives (A)–(D); domain, forcing, initial data, decay/periodicity, smoothness and energy conditions |
| P1-YM | Yang–Mills existence and mass gap | Constructive QFT; gauge theory; mathematical physics; operator algebras | Every compact simple gauge group; four-dimensional continuum theory; required axioms, local fields, short-distance behavior and spectral gap |
| P1-BSD | Birch and Swinnerton-Dyer | Arithmetic geometry; elliptic curves; L-functions; Selmer groups | Curve over Q; rank/order-of-vanishing statement; incomplete versus completed L-series; distinction from refined leading-coefficient formula |
| P1-HODGE | Hodge Conjecture | Algebraic geometry; Hodge theory; algebraic cycles | Smooth projective complex varieties; every codimension; rational (not integral) Hodge classes; cycle-class surjectivity |

These are expertise requirements, not endorsements or a list of named candidates.

## Invitation text

Subject: Independent mathematical review request — [campaign ID] target statement

Hello [reviewer],

We are seeking an independent mathematical review of the frozen target-statement transcription for [problem]. The requested task is deliberately limited: compare the transcription line-by-line with the linked official Clay Mathematics Institute statement, check that all quantifiers, hypotheses, domains, alternatives, normalizations and exclusions are preserved, and record either ACCEPT or REQUEST_CORRECTION.

This is not a request to endorse a proposed solution or to certify any research argument. No proof is being submitted for review as part of this statement-fidelity check.

Relevant source: [official CMI PDF URL]  
Frozen transcription: [repository path and immutable commit]  
Review form: `research/paper1/review/independent-review-template.md`

If you are willing, please provide your name, institutional affiliation (or an appropriate independent professional affiliation), relevant expertise, conflict-of-interest declaration, and the campaign(s) you can review. Please do not post private contact information publicly. The completed review should include the comparison date in UTC and a verifiable signature or institutional identity. If you identify an error, please mark REQUEST_CORRECTION and identify the exact passage; do not silently edit the frozen version.

Thank you,  
[project contact]

## Intake and acceptance protocol

1. Identify a reviewer through a legitimate professional channel; do not scrape or publish private contact details.
2. Confirm relevant expertise and that the reviewer is independent of the transcription and first-pass audit.
3. Record the reviewer's self-reported affiliation, conflict declaration, target ID, and UTC receipt date. Verify identity proportionately; do not infer it from an email display name alone.
4. Send the exact frozen source URL, transcription commit, and blank review form.
5. Preserve the returned original review artifact and its SHA-256. Record corrections as a new version; never overwrite the reviewed target silently.
6. Have a second project maintainer check completeness and independence metadata. This administrative check is not a substitute for the reviewer's mathematical comparison.
7. Change status only after the signed decision and artifact are retained. ACCEPT means transcription fidelity only, not proof validity.

## Recruitment ledger

No reviewer candidates, invitations, replies, or signed reviews are recorded by this packet.

| Campaign | Reviewer | Invitation | Response | Signed decision | Evidence artifact |
|---|---|---|---|---|---|
| P1-RH | NOT IDENTIFIED | NOT SENT | NONE | PENDING | NONE |
| P1-PNP | NOT IDENTIFIED | NOT SENT | NONE | PENDING | NONE |
| P1-NS | NOT IDENTIFIED | NOT SENT | NONE | PENDING | NONE |
| P1-YM | NOT IDENTIFIED | NOT SENT | NONE | PENDING | NONE |
| P1-BSD | NOT IDENTIFIED | NOT SENT | NONE | PENDING | NONE |
| P1-HODGE | NOT IDENTIFIED | NOT SENT | NONE | PENDING | NONE |

## Gate separation

- **Statement review:** may proceed now, independently of whether a candidate proof exists.
- **Mathematical reconstruction:** remains blocked until a substantive argument artifact is submitted, frozen and hashed. Use `review/independent-reconstruction-template.md` only after that gate.
- A second execution of the original code, AI paraphrase, citation, finite experiment, or CI pass is not independent mathematical reconstruction.
- A formal proof checker verifies the encoded proposition under its formal environment; separate human review is still needed for target fidelity and mathematical interpretation.

## Source of authority

Issue #747 defines the external-review objective and required evidence. The existing review and reconstruction templates remain the canonical receipt formats. This packet adds recruitment operations only; it does not change the frozen target statements or evidence policy.
