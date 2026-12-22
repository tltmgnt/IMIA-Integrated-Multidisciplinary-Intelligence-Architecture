# IMIA Milestone 28 — Evidence-Driven Research Portfolio Adaptation Ω

## Purpose
Close the feedback loop between Milestone 27 synthesis and Milestone 25 portfolio ranking. A verified synthesis report supplies structured signals; a bounded, explicit policy adjusts selected project scoring dimensions; the existing portfolio optimizer then recalculates rankings and dependency-aware budget recommendations.

## API
`EvidenceDrivenPortfolioAdapter(path=":memory:", optimizer=None)`
`adapt(synthesis_report=..., projects=..., portfolio_id=..., budget=..., weights=..., policy=None, max_projects_per_domain=None, preregistered_policy=None, now=None)`

Projects retain the Milestone 25 fields and may add caller-declared `proposition_keys` and `gap_ids` to link projects to synthesis output. The adapter verifies the report's supplied SHA-256 chain link before consuming it.

## Default policy
- Contradictions increase urgency and information-gain scores.
- Insufficient independence, mixed observations, and matched unresolved gaps increase evidence-gap and urgency scores.
- Cross-source agreement can modestly reduce evidence-gap score when no conflicting signal exists.
- All changes are bounded and clamped to [0, 1]. Policy increments are explicit, configurable, and recorded.

## Outputs and governance
The report records each project's linked signals, before/delta/after scores, rationale, optimizer report, source synthesis digest, and an append-only SHA-256 adaptation ledger. It always requires human review and resource authorization. No resources are committed, projects started, evidence promoted, or claim states changed.

## Limitations
The policy is a transparent heuristic, not a learned causal model. Project-to-proposition/gap links and synthesis provenance are caller-supplied. Hash-link verification does not authenticate the source identity or remote ledger. Portfolio allocation inherits the optimizer's greedy heuristic limitations. Human review remains mandatory.
