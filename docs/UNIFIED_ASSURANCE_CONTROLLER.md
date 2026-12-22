# Unified Scientific Assurance Controller Ω

## Scope
The controller combines the dependency gate, temporal registry, evidence lifecycle,
and bounded ISVEE reproduction for a local acceptance decision. It is a prototype,
not scientific certification or an authenticated governance service.

## Decision
For each node in the target's dependency closure, require internally consistent
artifact audit and passing verification, pinned dependencies, approved registry
review, non-stale status, current version-bound evidence metadata, allowlisted
review metadata, and successful bounded local reproduction. A blocked check
blocks the target. The result is AUTHORIZED_METADATA_ACCEPTANCE only when all
checks pass; scientific_validation and authenticated_authority remain false.
The caller supplies an aware evaluation time and reviewer allowlist. Evidence
references and reviewer identities are not independently authenticated.

## Operation
Construct AssuranceController with an EvidenceLifecycle instance. Call
evaluate(node, now=aware_datetime) for a read of the decision (an event is
recorded). Pass resolve=True to remove that target's queue entry only on success.
schedule() orders queued nodes by dependency depth, then ID. process_queue()
attempts each in that order; blocked items remain queued. It is a synchronous
batch, not a background scheduler. A new artifact version and fresh evidence
and review are required to recover a stale node under the existing registry
protocol. Dependency pins must match current artifacts.

## Limits and safety
The transaction protects a single evaluation and queue removal, not an entire
batch. The reproduction budget is per artifact, not a global time limit.
Legacy registry APIs remain callable and can bypass this controller; enforce
this boundary in the application before treating any result as accepted.
The controller does not automatically mark expired nodes stale or enqueue them
on its own: use EvidenceLifecycle.evaluate for invalidation and queueing.
No continuous monitoring, identity authentication, external evidence retrieval,
or independent institutional validation is implemented. A decision is valid
only for the evaluated snapshot and time; re-evaluate before use.

## Tests
Run the repository test suite, including tests/test_assurance_controller.py.
Tests cover successful queue release, missing evidence, expired ancestors,
reproduction budget and stale dependencies. Tests are authored; execution
and CI status must be confirmed separately.
