# End-to-end REMETHEON → IMIA pipeline

The pipeline command composes the existing report intake adapter and formalization task planner:

```bash
python -m imia.remetheon_pipeline path/to/agentic_research_report.json \
  --output artifacts/imia/formalization_plan.json
```

The output contains the validated intake bundle and formalization plan, retaining the report provider, AI-generated flag, claim reference, route identity, source provenance, assumptions, quantifier scope, and unresolved global bridge.

## Execution semantics

This command is a deterministic integration step. It does not call a model, execute model-authored text, create Lean source, invoke Lean/Mathlib, write the proof registry, or promote claims. If the source report came from REMETHEON's offline backend, the report is an orchestration fixture—not AI research. If it came from a configured model backend, its content is still unverified and requires human mathematical review.

## P-versus-NP sample

The integration test uses a clearly labeled P-versus-NP-shaped candidate to exercise the complete data path. It is not a novel result, a proved sublemma, or evidence that the Clay problem has been solved.

Run:

```bash
pytest tests/test_remetheon_pipeline.py
```
