# IMIA Theorem Prerequisite and Assumption Audit

## Purpose

The prerequisite audit checks whether researcher-declared assumptions and
claim prerequisites are registered, active, and represented by dependency
edges to the theorem claim. It also checks the associated formal-check and
human-approved theorem-to-claim traceability records.

## Findings

The audit reports deterministic findings for:
- missing assumption registrations;
- assumptions that are challenged, rejected, or retired;
- missing assumption-to-claim dependency edges;
- missing claim prerequisites or prerequisite edges;
- claim prerequisites not in SUPPORTED or REPRODUCED state;
- dependency cycles;
- formal checks that did not pass; and
- missing approved theorem-to-claim traceability.

The report is read-only and does not reopen, reject, or promote claims.

## Example

```python
from imia.prerequisite_audit import audit_theorem_prerequisites

report = audit_theorem_prerequisites(
    registry,
    claim_id="theorem-1",
    formal_check_id="lean-check-1",
    required_assumption_ids=("A-1",),
    required_claim_ids=("lemma-1",),
)
if not report["prerequisites_clear"]:
    print(report["findings"])
```

## Limits

The required assumption and claim lists are supplied by the researcher or
reviewer. The audit checks bookkeeping and declared graph structure; it cannot
infer whether a mathematical proof genuinely depends on a premise, whether
the premise set is complete, or whether a dependency edge is logically sound.
A clear report is not proof validity or scientific acceptance. TECT-X remains
the governed acceptance mechanism.
