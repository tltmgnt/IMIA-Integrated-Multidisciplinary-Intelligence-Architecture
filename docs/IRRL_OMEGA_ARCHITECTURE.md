# IRRL-Ω — Independent Research Review Layer

## Purpose

IRRL-Ω is IMIA's reusable protocol and contract layer for independent inspection,
reproduction, adversarial review, and reporting of research campaigns. It is not a
second proof registry or a mathematical truth oracle.

It reuses IMIA's proof registry, campaign evidence registry, theorem-to-claim
traceability records, and TECT-X governance boundary. IRRL records findings and
evidence references; it cannot change mathematical claim status.

## Trust boundaries

| Record | Establishes | Does not establish |
|---|---|---|
| SHA-256 check | Bytes match a declared digest | Source authenticity or author identity |
| Reviewer attestation | Expertise and conflict declaration were recorded | Verified credentials or absence of undisclosed conflicts |
| Rust validation | A record satisfies declared invariants | Correctness of its conclusions |
| Build replay | A pinned build was reproduced | Mathematical validity |
| Experiment replay | A specified experiment was reproduced | A universal theorem |
| Mathematical assessment | A reviewer recorded an assessment | Kernel-checked proof unless a separate formal artifact establishes it |
| Accepted review | Governance accepted a review record | Acceptance of the reviewed claim |

## Components

1. Versioned dossier: campaign ID, immutable revision, source commit, artifact roles,
   locators, SHA-256 digests, authorship metadata, and declared limitations.
2. Reviewer attestation: stable reviewer ID, expertise, explicit identity-assurance
   label, and conflict declaration. Self-attestation is never upgraded to verified identity.
3. Assignment gate: requires a conflict declaration, rejects declared conflicts, and
   prevents authors from reviewing their own dossier.
4. Lifecycle contract: enforces invitation, registration, conflict check, assignment,
   evidence access, review, submission, independent audit, reproduction disposition,
   and governance review.
5. Structured report: findings reference dossier artifacts and bind to the exact revision.
6. Reproduction record: build and experiment outcomes are separate; experiment replay
   requires environment, input, output digests, and execution-log artifact.
7. Governance boundary: no IRRL state named PROVEN exists; reports do not transition claims.

## Review workstreams

- Formalization: theorem declaration, proposition scope, definitions, imports, axiom and
  dependency report, admitted placeholders, and unresolved obligations.
- Mathematics: quantifiers, domains, assumptions, inference steps, lemmas, edge cases,
  alternative formulations, and counterexamples.
- Numerical methodology: precision, truncation, conditioning, error bounds, zero-finding
  methodology, and finite-to-global inference boundaries.
- Reproducibility: pinned source revision, toolchain, dependencies, environment, inputs,
  parameters, random seeds where applicable, outputs, logs, and digests.
- Adversarial review: counterexamples, hidden assumptions, circular dependencies, scope
  drift, and failure modes. Negative findings are first-class outputs.

## Security and integrity

Artifact hashes are recomputed over actual bytes. Dossier revisions are immutable IDs;
reports against stale revisions are rejected. Duplicate artifact and finding IDs are rejected.
Reviewer conflict declarations are mandatory; declared conflicts and self-review are rejected.
Public pseudonyms may be used. Private contact information belongs in a separate consent-
controlled system.

Hashes detect byte changes relative to a trusted digest; they do not authenticate who
created or supplied the bytes. Signatures, trusted timestamping, and key lifecycle are
separate deployment concerns. The Rust crate validates contracts; it is not a distributed
ledger or immutable storage service.

## Outcome semantics

Keep three outcomes distinct:
- build: reproduced / not reproduced / inconclusive / not run;
- experiment: reproduced / not reproduced / inconclusive / not run;
- mathematical assessment: not assessed / review completed / objection raised / inconclusive.

A Lean build is not theorem review. Numerical replay is not proof of an unbounded claim.
An accepted review is not a TECT-X claim transition.

## Integration contract

IRRL reports include exact dossier revision, digest, reviewer, scope, findings, reproduction
dimensions, and limitations. An adapter may link a report to an existing claim as evidence
and provenance, but must not modify claim status. TECT-X remains the independent governance
authority and requires its own human authorization.

## Current implementation limits

The Rust crate validates typed dossier, reviewer, lifecycle, reproduction, and report
contracts and verifies SHA-256 against supplied bytes. It does not yet provide web hosting,
identity-provider integration, signed reviewer credentials, durable append-only storage,
automated Lean axiom extraction, or sandboxed remote execution.
