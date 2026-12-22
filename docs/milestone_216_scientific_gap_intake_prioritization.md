# IMIA Milestone 216 — Universal Scientific Gap Intake & Prioritization

## Purpose

Add a structured intake and transparent prioritization layer to the 13-domain science portfolio. The engine records candidate research gaps, their disciplinary context, explicit scoring dimensions, evidence references, assumptions, safeguards, and unresolved blockers.

This milestone ranks **what to investigate first**. It does not determine what is true, prove novelty, certify significance, or declare a discovery.

## Intake record

Each gap includes:
- unique gap identifier and registered domain/discipline pair;
- concise gap statement and falsifiable research question;
- six 0–5 ratings: significance, uncertainty, evidence gap, tractability, feasibility, urgency;
- evidence-quality label and provenance references;
- explicit assumptions, blockers, and safeguards;
- workflow state and content digest.

The discipline must belong to the selected domain in the Milestone 215 catalog. Empty questions, invalid scales, unknown disciplines, and tampered records are rejected.

## Transparent priority model

Version: `weighted_investigation_priority_v1`

| Dimension | Weight |
|---|---:|
| Significance | 0.25 |
| Uncertainty | 0.20 |
| Evidence gap | 0.20 |
| Tractability | 0.15 |
| Feasibility | 0.15 |
| Urgency | 0.05 |

Each rating is an integer from 0 to 5. The weighted sum is normalized to 0–100 and rounded to two decimals. This is a prioritization heuristic, not a probability, truth score, novelty score, or scientific-impact measurement. Weights are versioned so later calibration does not silently rewrite historical rankings.

## Block / unblock control

- A gap in PROPOSED or UNDER_REVIEW cannot enter scheduling.
- An ACCEPTED_FOR_STUDY gap is eligible only when its blocker list is empty.
- Missing ethics approval, data permission, safety review, calibration, or other required authorization should be recorded as a blocker when applicable.
- Removing a blocker is not an automatic action: the responsible reviewer must verify and record the evidence in a future governed workflow.
- Blocked or unaccepted gaps remain visible in ranked output, after eligible items, with blockers preserved.

## Audit and scientific safeguards

- Records are content-addressed with SHA-256 digests.
- Ranking is deterministic, with gap ID as the tie-breaker.
- Evidence references and assumptions remain attached to each ranked item.
- No literature search, data collection, laboratory work, simulation, or human-subject activity is executed by this module.
- Domain experts must define valid rating rubrics and domain-specific ethics/safety gates before operational use.
- No generated score changes a claim, proof, theorem, or scientific acceptance state.

## Example

```python
from imia.scientific_gap_intake_216 import register_gap, prioritize_gaps

gap = register_gap(
    gap_id="life-regulatory-gap-001",
    domain_id="life_sciences",
    discipline_id="genetics",
    title="Candidate regulatory interaction",
    gap_statement="A specified interaction remains uncertain.",
    research_question="Under which conditions does factor A alter factor B?",
    significance=4, uncertainty=4, evidence_gap=5,
    tractability=3, feasibility=4, urgency=2,
    evidence_refs=("review:to-be-attached",),
    blockers=("domain review pending",),
)
report = prioritize_gaps((gap,))
```

The example is a synthetic intake record, not a finding or completed literature review.

## Acceptance criteria

1. Reject unregistered domains and mismatched disciplines.
2. Enforce six integer scores in the 0–5 range and exact versioned weights.
3. Produce deterministic 0–100 ranking with stable tie-breaking.
4. Keep blocked and unaccepted gaps visible but ineligible for scheduling.
5. Detect gap-record tampering and ranking invariant violations.
6. Preserve provenance references, assumptions, blockers, and safeguards.
7. Explicitly report that research was not executed and findings are not claimed.
8. Keep proof validity `NOT_VERIFIED` and scientific acceptance `NOT_ASSESSED`.

## Scope boundary / next work

This is a local intake and ranking primitive. It is not connected to literature APIs, institutional datasets, laboratory instruments, preregistration registries, ethics boards, or authenticated expert identities. Follow-on work should add evidence ingestion with source validation, reviewer attestations, calibrated domain-specific scoring, cross-domain duplicate/relationship detection, and actual experiment orchestration with reproducible execution receipts.
