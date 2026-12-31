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


## Durable run journal and TECT repair orchestration

`imia.agent_run_journal.AgentRunJournal` stores caller-supplied run snapshots in
append-only JSONL records. Sequence numbers, prior-record hashes, and canonical
payload hashes are replay-validated; malformed, reordered, duplicated, or
modified records fail closed. The implementation requires one writer per
journal path. A hash chain does not authenticate writers or prevent a privileged
actor from rewriting the complete file; use protected backups and external
integrity anchors for stronger rollback resistance.

Pass a journal to `run_agent_network(..., journal=journal)` to persist both
successful and partial runs. Persistence is opt-in. If journal append fails,
the returned result is marked incomplete while retaining in-memory proposals
and TECT-X history. Avoid storing credentials or secrets in payloads.

`imia.tect_pr_repair.TECTRepairOrchestrator` coordinates supplied read-only
review adapters for repository reconnaissance, CI triage, root-cause review,
patch review, test design, adversarial audit, and evidence control. Reports
must bind to the requested head SHA and include evidence references for a
review-ready dossier. The runtime does not supply an LLM, GitHub credentials,
sandbox, source-writing capability, approval, merge, or scientific acceptance.
A `READY_FOR_INDEPENDENT_REVIEW` dossier is not TECT-X ACCEPT.
