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
