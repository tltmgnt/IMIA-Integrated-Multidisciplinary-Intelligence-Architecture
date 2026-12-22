# Autonomous Assurance Enforcement & Recovery Ω

## Prototype scope
RecoveryWorker coordinates a synchronous evidence sweep and the existing
unified assurance controller. It is not a continuously running service.
Call run(now=aware_datetime) to evaluate evidence on every current head,
invalidate affected claims on failure, and attempt queued claims in dependency
order. A blocked attempt remains queued. Evaluation can repeat invalidations
and events on subsequent sweeps; production scheduling needs deduplication.

## Recovery protocol
1. Register a new artifact version with current dependency pins using recover.
2. Register a version-bound evidence manifest as part of that operation.
3. Obtain a separate registry review; the worker never approves automatically.
4. Re-evaluate through the unified controller with resolve=True.
5. Recover stale descendants separately, in dependency order. Restoring a
   foundation does not automatically restore its descendants.

The recover operation uses separate registry and evidence transactions. If
registration fails after the new version is written, the version remains
pending review and must be repaired. The now parameter is reserved for a
future recovery-time policy; the actual temporal check occurs at evaluation.

## Enforcement boundary and limitations
The worker is an application-level orchestration interface, not a mandatory
security boundary. Legacy registry methods remain accessible. Reviewer
allowlists and evidence references are metadata, not authenticated identities
or independently verified external evidence. There is no background daemon,
transactional job leasing, automatic retry policy, or independent scientific
certification. The caller must supply a trustworthy evaluation time. A new
artifact version can have the same content digest; version-bound evidence
and stale flags still require reassessment. Scientific validation remains false.

## Tests
tests/test_recovery_worker.py covers expiration, queue blocking, explicit
review before recovery, and nonautomatic descendant recovery. Tests are
authored; execution and CI must be verified separately.
