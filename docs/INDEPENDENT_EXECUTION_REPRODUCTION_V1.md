# W3.20 — Independent Execution Provenance and Reproduction

## Purpose

W3.20 introduces provenance records and comparison/review contracts for
independent computational reproduction. It builds on W3.12's bounded
deterministic engine; it does not claim that IMIA already has multiple
execution backends or an empirical experiment facility.

## Records and workflow

1. Retain the original W3.12 experiment record.
2. Attach caller-declared execution identity: backend and version, execution
   instance, platform, runtime, problem/result digests, and configuration and
   environment digests.
3. Register a separately executed reproduction with its own execution ID and
   provenance. This module does not schedule or execute it.
4. Compare records:
   - `INDEPENDENT_MATCH`: same problem digest, matching result digest, and
     distinct declared backend/environment identity.
   - `DIVERGENCE`: same problem digest and distinct declared environment,
     but different result digest.
   - `NOT_INDEPENDENT`: same declared execution environment.
   - `INCOMPARABLE`: problem digests differ.
   - `INSUFFICIENT_EVIDENCE`: malformed provenance or duplicate execution ID.
5. An explicit reviewer records acceptance, rejection, further reproduction,
   or inconclusive disposition.

## Assurance boundaries

- Environment and backend identity are caller declarations, not hardware
  attestation or proof that two operators/processes are independent.
- A digest supports integrity comparison; it does not authenticate its author.
- Matching computational outputs establish only reproducibility of the
  encoded computation under the recorded scope.
- Computational reproducibility is not empirical replication.
- Review records do not automatically promote knowledge or activate policy.
- No second backend, automatic execution, or external experiment is added in
  this milestone. A backend adapter and independently operated environment
  remain future implementation work.
