# Paper 1 six-problem packet integrity audit

## Purpose

Cross-checks each Millennium campaign's candidate argument, independent-reproduction request, and persistent workspace. Detects broken cross-links, inconsistent campaign identifiers, missing status boundaries, premature reviewer identity assignment, and accidental claim promotion.

## Run

```bash
python scripts/audit_paper1_six_problem_packets.py --root . --output artifacts/paper1-six-problem-packet-audit.json
pytest -q tests/test_paper1_six_problem_packet_audit.py
```

The command exits nonzero if any campaign packet is missing, malformed, or inconsistent.

## Assurance boundary

A passing audit establishes repository packet consistency only. It does not validate mathematical arguments, prove official statement fidelity, authenticate reviewer identity, establish organizational independence, or certify reproduction. It never promotes a claim.

## Continuous integration

The dedicated `Paper 1 six-problem packet integrity` workflow runs the adversarial fixture tests and then executes the audit against the six committed candidate, reproduction-request, and workspace records. It is triggered when any of those records, the audit script/tests, this document, or the workflow itself changes.

A successful workflow uploads `artifacts/paper1-six-problem-packet-audit/report.json` as the `paper1-six-problem-packet-integrity-<commit>` artifact for 90 days. The report is generated from the checked-out commit; it is not a mathematical proof, independent reproduction, or reviewer-independence attestation.

The workflow fails if any packet is missing, malformed, inconsistent, or if the audit command exits nonzero.
