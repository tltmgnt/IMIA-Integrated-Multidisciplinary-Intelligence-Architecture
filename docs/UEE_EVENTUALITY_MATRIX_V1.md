# Universal Eventuality Engineering — executable matrix v1

## Purpose

This catalogue turns the initial 140-case eventuality model into a versioned, machine-readable contract. It covers 12 operational domains with 10 fault patterns each, plus 20 cross-domain interactions. It is deliberately bounded: it is not a claim that all possible events in an open software ecosystem have been enumerated.

## Fail-closed decision semantics

- **ACCEPT** — accept only when the declared preconditions and evidence gates are satisfied.
- **REJECT** — reject invalid, unauthorized, forged, replayed, or contract-violating input.
- **REVALIDATE** — rerun affected checks when the source revision, environment, policy, or evidence is stale.
- **ESCALATE** — stop automated progression and require an authorized human or independent authority.
- **BLOCK** — prevent progression because required information, evidence, or safe state is absent.

A scenario catalogue entry is not an execution result. Every scenario starts at `SPECIFIED`. A status can advance only when evidence references are attached and reviewed. The validator checks catalogue integrity and status/evidence consistency; it does not execute the scenarios or authenticate evidence.

## Domains

| ID | Domain | Cases |
|---|---|---:|
| A | Request, initialization, requirements | 10 |
| B | Repository and Git state | 10 |
| C | Baseline, diagnosis, TGA-Ω | 10 |
| D | Agent coordination and worker execution | 10 |
| E | Repair planning and implementation | 10 |
| F | Testing and CI | 10 |
| G | Evidence and provenance | 10 |
| H | Security and adversarial behavior | 10 |
| I | Persistence, recovery, temporal state | 10 |
| J | Independent verification and scientific assurance | 10 |
| K | Governance and authorization | 10 |
| L | Reporting, observability, lifecycle | 10 |
| X | Cross-domain interactions | 20 |

## Validation

Run:

```bash
python tools/validate_eventuality_matrix.py
python -m unittest tests.test_eventuality_matrix -v
```

The validator rejects duplicate IDs, invalid severities/dispositions/statuses, incomplete evidence requirements, domain-index mismatches, and status advancement without evidence references.

## ResearchOS Ω / TECT acceptance boundary

To promote a scenario beyond `SPECIFIED`, attach evidence tied to the exact source revision and scenario ID. A `TESTED` status requires executable test evidence; `INDEPENDENTLY_REPRODUCED` requires a distinct verifier and reproducible inputs; `ACCEPTED` requires the applicable governance decision. A passing test is not a formal proof, and a catalogue entry is not evidence of mitigation.

## Roadmap

- **E1 — Versioned scenario catalogue:** implemented in this increment.
- **E2 — Catalogue integrity validator:** implemented in this increment.
- **E3 — Mutation/regression tests for validator invariants:** implemented in this increment.
- **E4 — Scenario-to-executable-test mapping:** pending; scenarios remain `SPECIFIED`.
- **E5 — Authenticated worker receipts and isolated execution:** pending.
- **E6 — Adversarial execution harness and independent reproduction:** pending.
- **E7 — TECT-X evidence-backed status transitions:** pending integration with the existing Rust controller.

No scenario is marked implemented, tested, independently reproduced, or accepted by this catalogue commit.
