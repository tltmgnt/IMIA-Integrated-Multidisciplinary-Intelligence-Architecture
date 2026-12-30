# Novelty claim coverage audit

Run the local path mapper first, then the GitHub evidence collector, then this audit:

```sh
python scripts/map_novelty_evidence.py --root . --output artifacts/novelty-evidence-map.json
GITHUB_TOKEN=... python scripts/collect_novelty_github_evidence.py --repo tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture --output artifacts/novelty-github-evidence.json
python scripts/audit_novelty_claim_coverage.py --path-map artifacts/novelty-evidence-map.json --github-evidence artifacts/novelty-github-evidence.json
```

The audit reports per-cluster structural gaps: uncited source paths, missing cited paths, absent PR references, unavailable PR metadata, missing SHAs, and pending/failed/unavailable check evidence. It consumes the outputs of the existing local mapper and GitHub collector; it does not make network calls itself.

`STRUCTURALLY_MAPPED` means only that the supplied records contain no detected structural gap. It does not mean the cited source implements the claim, that the PR is sufficient evidence, or that the claim is scientifically valid or novel. Human reviewers must inspect the code, tests, exact workflow evidence, domain assumptions, and prior art before changing any disposition.

The report intentionally keeps source-to-claim semantics, implementation correctness, scientific validity, and prior-art novelty as `NOT_ASSESSED`. Missing citations are evidence gaps, not proof of absent implementation.
