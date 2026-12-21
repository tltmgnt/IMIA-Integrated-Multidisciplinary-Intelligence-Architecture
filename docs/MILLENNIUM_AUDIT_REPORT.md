# Reproducible Millennium Workspace Audit

## Purpose

The portfolio audit produces a deterministic JSON report and a readable Markdown summary for all six open Millennium research workspaces. It measures workspace initialization, researcher-authored obligation metadata, dependency graph structure, declared assumptions, evidence references, and formal-check records.

It is **not** a mathematical proof engine and does not establish that any Millennium problem has been solved.

## Run

From the repository root:

```bash
python -m imia.millennium_audit_report \
  --directory research/millennium \
  --json-out artifacts/millennium-audit.json \
  --markdown-out artifacts/millennium-audit.md
```

The module is also callable:

```python
from imia.millennium_audit_report import build_millennium_audit_report

report = build_millennium_audit_report("research/millennium")
print(report["summary"])
```

## Determinism and provenance

- Problems are emitted in the stable order returned by the Millennium registry.
- Each initialized workspace is hashed from its exact source bytes with SHA-256.
- The portfolio report digest is calculated from canonical JSON (sorted keys, compact separators) and excludes timestamps.
- Missing and invalid workspaces are represented as explicit states; one malformed workspace does not prevent the other five from being reported.
- The report is read-only and does not update obligations, claims, registries, or verification states.

## Metrics

The report distinguishes:
- workspace status: `AUDITED`, `NOT_INITIALIZED`, or `INVALID_WORKSPACE`;
- obligation counts by researcher-assigned status;
- target roots explicitly mapped to the target claim;
- reachable and disconnected obligations;
- unresolved obligations, cycles, and declared assumptions;
- evidence links and formal-check records.

No completeness percentage is reported. The initial obligation lists are explicitly labeled starter scaffolds and are not exhaustive decompositions of the mathematical problems.

## Interpretation safeguards

- A missing target-root mapping is an audit error, not something inferred from prose.
- `DISCHARGED_PROPOSED` is not mapped to `VERIFIED`.
- A formal-check record is only evidence about its encoded artifact under its declared assumptions, dependencies, and trusted environment.
- Even a structurally valid dependency graph does not imply a valid proof.
- The generated report always records zero complete proofs and zero solutions claimed.

The six research tracks remain open until a complete, correct proof (or qualifying disproof for the relevant problem), independent mathematical scrutiny, and applicable Clay Mathematics Institute acceptance requirements are satisfied.
