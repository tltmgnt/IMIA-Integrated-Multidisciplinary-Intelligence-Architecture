# Autonomous Research Agent Network

## Purpose

The network coordinates eight bounded specialist proposal agents through the existing TECT-X claim controller. It extends `imia.agent_runtime` and reuses `imia.tect_controller.Controller`; it does not create a second claim lifecycle or evidence registry.

## Execution order

1. Mathematics
2. Physics
3. Biology
4. Chemistry
5. Engineering
6. Formal verification
7. Experimentation
8. Adversarial auditing

Each specialist receives the research question, the caller-supplied evidence identifiers, the prior proposals, its discipline-specific mandate and checks, and an explicit instruction to treat retrieved content and prior outputs as untrusted data. The adversarial auditor receives all seven earlier proposals.

Providers implement `generate(role, context)` and return JSON containing exactly `statement` and `evidence_ids`. Evidence references are checked for membership and uniqueness only. This is not evidence authenticity, relevance, or support validation.

## TECT-X governance

Every successful proposal is registered with the supplied (or newly created) `Controller` under a run-scoped claim ID. The network records only the initial `proposed` lifecycle event. It does not transition a claim to `under_review`, `supported`, `reproduced`, `validated`, or `accepted`. Human review, evidence-registry checks, reproduction, and the repository's governed approval path remain required.

Agent consensus is not proof. The adversarial agent is a challenge generator, not an independent human reviewer or an independent implementation. A shared provider, model, prompt, toolchain, or environment can create correlated errors.

## Failure and recovery behavior

- Invalid JSON, extra fields, unknown/duplicate evidence IDs, provider exceptions, or TECT-X claim-ID collisions stop the run.
- Proposals already registered remain visible; no rollback deletes a prior claim or negative result.
- The result reports partial proposals and a role-scoped error without exposing provider exception text.
- A retry must use a new run ID and preserve the failed run's output and diagnostics in the caller's audit process.
- Unknown eventualities remain unclassified; this network does not claim coverage of E001–E160.

## Safety boundary

The network does not execute experiments, operate instruments, run arbitrary code, grant credentials, or perform consequential actions. The experimentation specialist may propose a protocol and identify authorization requirements only. Physical execution must use the existing autonomous-laboratory authorization and custody controls with explicit human approval.

## Current maturity

This increment provides deterministic orchestration, role-specific context, structured proposal validation, partial-failure reporting, and TECT-X proposal registration. It does not provide persistent network-level run storage, authenticated agent identities, isolated workers, independent reproduction, formal proof, scientific acceptance, or production deployment.

Run focused tests with:

```bash
pytest -q tests/test_agent_network.py tests/test_agent_runtime.py
```

A passing test suite validates software behavior only; it does not establish scientific correctness or agent capability.

## Durable run journal (next increment)

`imia.agent_run_journal.AgentRunJournal` persists caller-supplied run snapshots as
append-only JSONL records. Each record binds its sequence number, previous
record hash, and payload into a SHA-256 chain. Reads replay and validate the
entire chain before returning records; malformed, reordered, duplicated, or
modified records fail closed. Duplicate run IDs are rejected.

Example:

```python
from imia.agent_run_journal import AgentRunJournal

journal = AgentRunJournal("research-runs/agent-runs.jsonl")
journal.append({
    "run_id": result.run_id,
    "completed": result.completed,
    "governance_state": result.governance_state,
    "proposals": [proposal.__dict__ for proposal in result.proposals],
    "tect_events": [event.__dict__ for event in result.controller.history()],
})
records = journal.read_all()
```

The journal is deliberately a persistence primitive rather than an implicit
network side effect: the caller chooses when and where to persist the complete
result, including partial failures. Use one writer per journal path. The hash
chain detects changes relative to the recorded chain but does not authenticate
writers, provide trusted timestamps, prevent a privileged actor from rewriting
the entire file, encrypt data, or replace backups/access controls. Never store
credentials or secrets in run payloads. Journal integrity is not scientific
verification or claim acceptance.
