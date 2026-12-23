"""M57: bounded reproduction and evidence-scoped assurance.

The caller supplies a trusted executor. Distinct labels are not proof of
organizational independence; agreement is not a proof of a scientific claim.
"""
from dataclasses import dataclass
from .evidence_registry import Experiment


@dataclass(frozen=True)
class ReproductionAssessment:
    original_id: str
    reproduction_id: str
    original_executor: str
    repeat_executor: str
    comparison: str
    status: str


def reproduce(registry, original_id, reproduction_id, original_executor,
              repeat_executor, executor):
    """Run one trusted executor on the recorded method, version and inputs.

    Executor receives (method, version, inputs, scope) and returns a nonempty
    string. Exceptions propagate; no successful record is written on failure.
    Executor identities are caller assertions, not authenticated attestations.
    """
    if not all(isinstance(x, str) and x.strip() for x in
               (original_executor, repeat_executor, reproduction_id)):
        raise ValueError("executor labels and reproduction ID required")
    if original_executor == repeat_executor or original_id == reproduction_id:
        raise ValueError("distinct executor labels and record IDs required")
    original = registry.get(original_id)
    output = executor(original.method, original.version, original.inputs, original.scope)
    if not isinstance(output, str) or not output.strip():
        raise ValueError("executor must return a nonempty output")
    repeat = Experiment(reproduction_id, original.method, original.version,
                        original.inputs, output, original.scope, original_id)
    registry.add(repeat)
    comparison = registry.compare(original_id, reproduction_id)
    status = {"AGREEMENT": "REPRODUCED_WITHIN_SCOPE",
              "DISAGREEMENT": "CONFLICT_REQUIRES_REVIEW",
              "INCONCLUSIVE": "INCONCLUSIVE"}[comparison]
    return ReproductionAssessment(original_id, reproduction_id, original_executor,
                                  repeat_executor, comparison, status)
