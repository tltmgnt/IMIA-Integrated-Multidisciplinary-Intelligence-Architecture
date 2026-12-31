# ResearchOS M1-M12: End-to-End Curriculum and Implementation Contract

## Purpose

This document defines the complete ResearchOS | TECT learning and implementation
path from foundations through an independently reviewed v1.0 release. It is
both a curriculum map and an engineering acceptance contract.

The repository already contains substantial implementations across these
domains. This plan integrates and validates those components; it does not
authorize duplicating existing subsystems or treating file presence as proof
of completion.

## Governing architecture

`Human request -> ResearchOS orchestrator -> typed agents and domain adapters
-> evidence/provenance intake -> verification and adversarial challenge
-> knowledge/dependency graph -> quantitative assurance -> TECT-X
-> human authorization -> append-only ResearchEventStore -> monitoring/recovery`

The system must preserve these distinctions:

- Generated output is a proposal, not accepted knowledge.
- Evidence integrity is not source authenticity.
- Source authenticity is not claim truth.
- Test success is not mathematical proof.
- Assurance score is not authorization.
- An event record is not proof that the recorded event occurred unless its
  source and provenance are authenticated.
- Missing, stale, contradictory, or untrusted evidence must fail closed.

## M1-M12 curriculum

| Milestone | Curriculum | Required implementation and evidence |
|---|---|---|
| M1 | Foundations, claims, evidence, event sourcing | Typed claim/evidence contracts, append-only event store, replay/collision/restart tests |
| M2 | Evidence quality, exact-head verification, reproducibility | Evidence policies, verification records, stale-source and independence tests |
| M3 | Epistemic state machines and TECT-X | Guarded state transitions, policy versioning, scoped human authorization |
| M4 | Knowledge graphs and dependency reasoning | Claim/evidence lineage, contradiction preservation, transitive invalidation |
| M5 | Adversarial verification | Red-team challenges, counterexample validation, independent reproduction |
| M6 | Quantitative assurance | Calibration, uncertainty, risk, TGA Omega gaps, non-compensatory gates |
| M7 | Provenance and auditability | Signed attestations, key trust/revocation, artifact digests, anti-rollback history |
| M8 | AI model integration | Typed agent contracts, model/version provenance, bounded tools, output quarantine |
| M9 | Autonomous research workflows | Budgeted orchestration, scheduler, cancellation, recovery, execution receipts |
| M10 | Security and governance | Least privilege, policy signatures, authorization lifecycle, monitoring and incident response |
| M11 | APIs, interfaces, deployment | CLI/operator application, deployment manifests, secrets/configuration boundaries, observability |
| M12 | Integrated validation and v1.0 | Exact-head CI, end-to-end scenarios, independent reproduction, release dossier, human sign-off |

## Detailed milestone deliverables

### M1 — Foundations
- Establish immutable identities for claims, evidence, events, and research sessions.
- Use canonical serialization and append-only storage.
- Verify replay idempotency, identity collisions, atomic batches, restart recovery,
  hash-chain integrity, and failed-recovery quarantine.
- Deliver: event-store contracts, schema, tests, and architecture guide.

### M2 — Evidence and verification
- Bind every evidence record to a claim, source revision, acquisition method,
  verifier, and artifact digest.
- Distinguish success, failure, queued, cancelled, timeout, skipped, missing,
  stale, and infrastructure-unavailable outcomes.
- Require exact-head checks for software repair acceptance.
- Deliver: evidence policy, verification adapters, reproducibility matrix.

### M3 — Epistemic control
- Implement explicit claim states and TECT-X dispositions:
  ACCEPT, REJECT, REVALIDATE, ESCALATE, BLOCKED.
- Separate assessment, authorization, execution, and audit.
- Enforce optimistic concurrency, transaction/recovery rules, scoped approvals,
  expiry, revocation, and nonce/replay controls.
- Deliver: state-machine tests and authorization audit trail.

### M4 — Knowledge and evidence graphs
- Model claims, evidence, artifacts, experiments, policies, verifiers,
  assessments, approvals, and events.
- Preserve SUPPORTS, CONTRADICTS, DEPENDS_ON, DERIVED_FROM, SUPERSEDES,
  INVALIDATES, and AUTHORIZED_BY relationships.
- Propagate invalidation to dependent claims without rewriting history.
- Deliver: graph invariants, temporal lineage, contradiction and propagation tests.

### M5 — Adversarial verification
- Assign separate producer, evidence-curator, red-team, verifier, auditor,
  arbiter, and human-authorizer roles.
- Validate proposed counterexamples independently.
- Track correlated failure modes and preserve disagreement.
- Deliver: threat model, challenge lifecycle, adversarial and mutation tests.

### M6 — Quantitative assurance
- Track evidence integrity, provenance, relevance, sufficiency, independence,
  reproducibility, contradiction resolution, temporal validity, methodological
  rigor, and governance.
- Keep calibration, uncertainty, operational risk, and TGA Omega gap analysis
  as distinct quantities.
- Mandatory gates override aggregate scores.
- Deliver: calibration reports, risk policy, uncertainty propagation, EVSI
  experiment prioritization, and policy-specific thresholds.

### M7 — Provenance and auditability
- Sign canonical evidence envelopes with scoped signing identities.
- Check key ownership, permitted purpose, validity, revocation, and policy version.
- Retain signed workflow and reproduction attestations and immutable event lineage.
- Deliver: signed attestations, trust registry, revocation and tamper tests.

### M8 — AI model integration
- Define typed input/output contracts for model-backed agents.
- Record provider/model identifier, model version where available, prompt/template
  digest, tool permissions, execution identity, and output artifact identity.
- Quarantine untrusted model output until verified.
- Require deterministic validation around nondeterministic generation.
- Deliver: model adapter interface, bounded tool broker, failure and injection tests.

### M9 — Autonomous research workflows
- Compose agents, schedulers, experiments, and verification as bounded tasks.
- Enforce budgets, deadlines, cancellation, dependency constraints, and retry policy.
- Persist task dispatch, execution receipts, failures, and recovery observations.
- Reconcile interrupted external actions before retrying.
- Deliver: end-to-end research run with restart/recovery and resource accounting.

### M10 — Security and governance
- Apply least privilege and isolate agent workspaces.
- Protect secrets and signing keys; never expose private key material to agents.
- Sign/version policy state and prevent rollback.
- Monitor drift, revocation, anomalous actions, and evidence integrity.
- Deliver: threat model, access-control tests, incident and revocation workflows.

### M11 — APIs, interfaces, and deployment
- Expose read-only status and authorized write operations through explicit APIs.
- Provide operator visibility into evidence, limitations, blockers, and event lineage.
- Add reproducible packaging, environment configuration, health checks, logging,
  metrics, backup, and recovery documentation.
- Deliver: deployable service/interface and operations runbook.

### M12 — Integrated validation and release
- Run cross-milestone scenarios from user request through final TECT-X decision.
- Verify exact commit, workflow revision, required checks, and artifact identity.
- Execute adversarial, fault-injection, concurrency, and recovery tests.
- Obtain independent reproduction and human release approval.
- Publish a versioned dossier with limitations and unresolved risks.
- Deliver: release candidate, test evidence, independent review, signed release record.

## Cross-cutting acceptance gates

1. **Identity:** IDs are unique; collisions fail closed.
2. **Integrity:** canonical digests and event-chain verification succeed.
3. **Authenticity:** producer and verifier identities are trusted and scoped.
4. **Freshness:** evidence binds to the current source and policy revisions.
5. **Independence:** verifier diversity is assessed, not inferred from different names.
6. **Contradictions:** counterevidence is preserved and adjudicated.
7. **Recovery:** interrupted operations reconcile before retry or acceptance.
8. **Security:** untrusted agents cannot alter policy, keys, or protected state.
9. **Authorization:** consequential actions require scoped human approval.
10. **Auditability:** every state change and decision has append-only provenance.
11. **Reproducibility:** required checks and independent reproduction use identified inputs.
12. **Epistemic boundary:** no score, signature, CI result, or agent consensus is
    represented as proof beyond the method's actual scope.

## Implementation evidence inventory

Run:

```bash
python -m imia.researchos_curriculum --repo-root . \
  --output researchos-m1-m12-inventory.json
```

The report inventories the source, test, and documentation artifacts mapped to
each milestone and records SHA-256 digests. Its status is intentionally
`NOT_VERIFIED`: artifact presence is not test execution, exact-head CI,
independent reproduction, or human acceptance.

## Delivery sequence and parallelism

M1-M7 are the trust and epistemic foundation. M8-M11 can be developed in
parallel only against the stable contracts for evidence, identity, events,
policy, and authorization. M12 integrates and validates all streams. Work may
proceed in parallel, but acceptance dependencies cannot be skipped.

## Definition of done

M1-M12 is complete only when each milestone has:
- implementation linked to a specific commit;
- focused unit and integration tests;
- adversarial and failure-mode coverage;
- exact-head CI evidence;
- independently reviewed evidence where required;
- documentation of assumptions and limitations;
- TECT-X disposition and required human authorization.

A roadmap entry or artifact inventory alone never marks a milestone complete.

## PR #1227 — M9/M12 curriculum linkage (pending validation)

M9 durable research execution now includes append-only action attempt identity, stable idempotency-key reuse, uncertain-result capture, restart after interrupted intent, and fail-closed semantic ledger validation. M12 acceptance adds adversarial failure-injection cases and a local eventuality overlay, but this increment is not complete until exact-head CI passes and the residual adapter-capability/unknown-event gaps are dispositioned. This work does not establish independent reproduction or formal proof.
