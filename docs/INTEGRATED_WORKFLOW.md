# IMIA 1.4: integrated scientific workflow

`integrate` accepts a completed agent run, validated evidence records, explicit review decisions and an actor. It checks evidence IDs and delegates review validation to the review gate, then constructs a fresh TECT-X controller. Unreviewed proposals remain proposed. A positive review can support a claim; a negative review rejects it. A reported successful reproduction can be recorded separately using `record_reproduction`.

## Example

```python
from imia.agent_runtime import Proposal, RunResult
from imia.evidence import EvidenceRecord
from imia.review_gate import ReviewDecision
from imia.integrated_workflow import integrate

e = EvidenceRecord.now(evidence_id="e1", source_id="s1", locator="table 1",
                       evidence_type="observation", method="measurement")
run = RunResult((Proposal("hypothesis", "A testable claim", ("e1",)),), True)
review = ReviewDecision(0, "reviewer", "Reviewed measurement", ("e1",), True)
controller = integrate(run, (e,), (review,), "agent")
controller.save("memory.json")
```

## Boundaries

This is a bounded integration prototype, not an autonomous scientific validation system. Evidence validation checks required metadata and ID membership, not authenticity or logical support. Review decisions are caller supplied. Reproduction records are caller supplied; the helper checks required fields and evidence membership but does not establish independence or repeat an experiment. The caller must provide the correct registered ID set. The controller stores the reproduction ID and transition details, not the full structured reproduction record. Persist the full record and evidence registry separately for audit. JSON memory is single-writer and not crash-safe or tamper-evident.

## Testing

Run `python -m pytest` from the repository root after installing the project and test dependencies. The integrated tests cover review gating, unknown and duplicate evidence, reproduction preconditions, and memory replay. They do not establish scientific accuracy or performance.

## Next

Persist the complete evidence and reproduction records with run-scoped identifiers, add a real provider and an end-to-end benchmark, and test failure recovery before claiming production readiness.
