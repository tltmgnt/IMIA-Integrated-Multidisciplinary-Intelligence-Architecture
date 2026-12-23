# TIC finding-to-claim linkage v1

## Purpose

`imia.tic-claim-links.v1` records explicit relationships between a TIC finding and a registered `ProofRegistry` claim. A claim in `PROPOSED` state may represent a candidate hypothesis; the link layer does not introduce or infer a separate hypothesis ontology.

## Link relations

- `SUPPORTS`: finding is proposed as evidence relevant to the claim.
- `CONTRADICTS`: finding is proposed as counterevidence.
- `QUALIFIES`: finding limits the claim's scope or assumptions.
- `ADDRESSES`: finding relates to a structural gap in the claim's subject.

Proposals are immutable records and begin in `PENDING_REVIEW`. Review decisions are stored as separate append-only events. `current_link(link_id)` returns an effective view with the review decision overlaid; it does not rewrite the original proposal. A link may be reviewed only once in this version. Multiple distinct links, including supporting and contradictory links to the same claim, are retained independently.

## Assurance boundary

Creating or reviewing a link never changes claim status, claim evidence IDs, or proof-registry contents. `ACCEPTED` means the relationship was accepted as a link, not that the claim was proven or promoted. Review metadata is an audit reference; the referenced review artifact is not authenticated by this module.

Each proposal captures the finding digest to detect later finding changes. Registry validation reports stale digests, missing claims/findings and evidence references not carried by the finding. It does not establish evidence quality, source authenticity, causal relevance, logical entailment or scientific truth.

## Serialization and compatibility

The v1 envelope stores `links` and `review_events`. Older v1 payloads that stored review fields directly on a link are migrated into review events on load. Malformed record shapes, duplicate identifiers and duplicate review events are rejected.

## Minimal use

```python
links = TICClaimLinkRegistry()
links.propose(
    finding,
    proof_registry,
    link_id="link-001",
    claim_id="hypothesis-001",
    relation="CONTRADICTS",
    rationale="Observed result is a candidate counterexample.",
)
links.review(
    "link-001",
    decision="NEEDS_MORE_EVIDENCE",
    reviewer="reviewer-id",
    review_record_id="review-artifact-id",
)
effective = links.current_link("link-001")
```
