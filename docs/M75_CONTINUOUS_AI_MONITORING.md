# M75 — Continuous AI-System Monitoring and Assurance Gates

## Purpose

M75 extends the M74 point-in-time audit packet with content-addressed monitoring events and explicit operational gate recommendations. It is designed for ongoing assurance as model versions, prompts and policies, tool permissions, data sources, memory configuration, and deployment context change.

This work is informed by NIST AI 800-4 (2026), which describes the need for post-deployment monitoring and identifies functionality, operational, and other monitoring challenges, including drift, fragmented logging, and the need to combine automated and human-validated monitoring. It also aligns conceptually with NIST AI RMF MANAGE 4.1 on post-deployment monitoring, feedback, appeal and override, decommissioning, incident response, recovery, and change management. These are design references, not a claim of NIST certification or compliance.

## Event evidence

Each event binds:
- system ID and version;
- event type and severity;
- timezone-aware observation time and sequence;
- a canonical system snapshot and SHA-256 snapshot digest;
- structured details;
- previous-event digest and current event digest.

The event chain is deterministic and tamper-evident relative to a trusted anchor. It is not producer-authenticated. Production deployment should anchor event heads in an independently controlled append-only store and sign ingestion receipts using a key enrolled outside the monitored system.

## Gate recommendations

The evaluator returns one of three advisory states:

- CONTINUE: no configured hold/review condition was triggered and the snapshot matches the supplied approved baseline.
- HUMAN_REVIEW: a configured high-severity or risk-tolerance condition requires human adjudication.
- HOLD_AND_ESCALATE: evidence is invalid/incomplete, snapshot differs from baseline, a monitor fails, a critical incident occurs, or a protected configuration changes without a newly approved baseline.

M75 does not execute rollback, shutdown, credential revocation, or deployment actions. Operational actions require separately authorized control-plane integrations, a tested recovery plan, and human authorization appropriate to the deployment's risk.

## Explicit non-claims

M75 does not:
- certify a system as safe or compliant;
- prove event producers are honest or telemetry is complete;
- authenticate runtime measurements;
- detect all drift, attacks, or emergent behaviors;
- establish that configured thresholds are appropriate for every deployment;
- automatically stop, roll back, or modify a running system;
- promote scientific or mathematical claims.

A clean heartbeat or CONTINUE recommendation is not evidence that unobserved failures are absent.

## Tests

Tests cover valid event chaining, tampering, broken linkage, monitor failure, configuration changes, high-severity review, baseline mismatch, clean heartbeat, invalid timestamps/types, non-finite snapshot data, and system identity mismatch.

## References

- NIST AI 800-4, Challenges to the Monitoring of Deployed AI Systems (2026): https://doi.org/10.6028/NIST.AI.800-4
- NIST AI RMF Core, MANAGE 4.1: https://airc.nist.gov/airmf-resources/airmf/5-sec-core/
- NIST AI RMF Playbook, MANAGE 4: https://airc.nist.gov/airmf-resources/playbook/manage/

M75 is an IMIA implementation proposal informed by these public references; it is not endorsed, validated, or certified by NIST.
