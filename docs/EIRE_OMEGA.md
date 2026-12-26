# EIRE-Ω: Eventuality Intelligence and Resilience Engine

## Mission
Discover, classify, contain, investigate, recover from, and learn from events affecting research, curriculum, evidence, agents, software, and publication.

EIRE-Ω complements TGA-Ω (structural gaps), PEA-Ω (measurement assurance), ResearchOS (evidence/provenance), and TECT governance (claim-state authorization). It does not replace these systems or authorize claim promotion.

## Architecture
1. Detect events from agents, CI, source monitors, validators, and human reports.
2. Validate event schema, severity, scope, timestamps, and evidence references.
3. Assess risk only when a probability estimate is supplied; preserve unknown probabilities as unknown.
4. Traverse artifact dependencies to identify downstream impact.
5. Screen declared source/model/dependency/assumption overlap for common-cause risk.
6. Contain critical, systemic, unauthorized, and integrity-compromised events.
7. Preserve competing explanations and evidence during investigation.
8. Require checkpoint identity, idempotency, deterministic replay evidence, and external-effect reconciliation before recovery.
9. Require verification references before event closure.
10. Persist content-addressed checkpoints in the local journal and verify their SHA-256 digest before restoration.
11. Generate compound-event hypotheses and discover unregistered event types for isolated simulation and independent review; hypotheses are not incident facts and never auto-update policy.
12. Keep claim promotion under separate human governance.

## Risk model
For supplied probability p, impact I, and exposure X, R=pIX. A supplied interval [p_l,p_u] maps to [p_l I X,p_u I X]. This is a prioritization heuristic, not a calibrated loss model. Missing p yields UNQUANTIFIED.

## Temporal and distributed guarantees
Timestamps require timezone offsets. Deadline checks classify overdue work but do not guarantee scheduler execution. SQLite journaling is local transactional append with idempotency keys. It does not provide distributed consensus, cross-database atomicity, exactly-once external effects, or protection from every physical storage failure. Replay requires deterministic replay evidence and reconciled external effects.

Temporal freshness checks identify overdue and stale work when a caller supplies timestamps and a staleness threshold. They classify state; they do not provide a scheduler or guarantee a deadline will be met.

Policy changes are proposal-only. A content digest identifies the proposed change, but independent review and authorized deployment are required before it can take effect.

## Correlated failure
Shared metadata can reveal common-cause risk. Distinct metadata cannot prove statistical independence. High-impact conclusions should use independent data acquisition, different methods, and qualified human review.

## Safety invariants
- Unauthorized actions are blocked and escalated.
- Critical or integrity-compromised events are contained.
- EIRE never automatically promotes a scientific claim.
- Closure requires verification references.
- Event records are append-only through the journal API.
- Invalid lifecycle transitions are rejected.
- Unknown probabilities and missing evidence remain unknown.
- Compound-event discovery creates hypotheses, not incidents.
- Terminal events cannot silently reopen.
- Publication authorization remains outside autonomous agent authority.

## Validation boundary
Python tests cover risk intervals, unknown probabilities, dependency closure, fail-closed responses, transitions, correlation warnings, deadlines, recovery preconditions, idempotent replay, claim governance, compound scenarios, and registry validation. Rust separately enforces typed event contracts. Passing tests proves only tested software properties, not scientific validity or production resilience.
