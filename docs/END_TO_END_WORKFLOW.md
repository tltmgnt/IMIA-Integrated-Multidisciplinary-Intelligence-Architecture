# IMIA 1.0 — End-to-End Bounded Optimization Workflow

## Purpose

This increment connects the existing scientific representation and analysis foundation into one runnable, auditable workflow for a narrow problem class: finite bounded integer optimization with linear objective and constraints.

## Workflow mapping

1. **Register / TOPOS + UMDG:** validate the problem contract and create a structured representation of decision variables, objective, and constraints.
2. **MMRE:** select exhaustive bounded integer enumeration because all variables have finite integer bounds and the state count fits the execution budget.
3. **ADE:** enumerate feasible assignments and emit the best candidate under the declared objective.
4. **FVIE:** independently re-evaluate variable bounds, every declared constraint, and the objective value.
5. **RSMI:** create a versioned JSON run artifact containing the original problem, digests, method decision, candidate, verification result, limitations, and a hash-linked event sequence.

This is a bounded demonstration of the IMIA pipeline, not a general optimizer or domain-grade scientific verification system.

## Input contract

- problem_id and title
- variables: named finite integer min/max bounds
- objective: min or max sense and integer coefficient map
- constraints: named linear expressions with integer coefficients, <=, >=, or ==, and integer right-hand side

All referenced variables must exist. Invalid, fractional, unbounded, or oversized problems fail closed. The default maximum search space is 100,000 assignments.

## Run

~~~bash
pip install -e ".[dev]"
imia solve examples/bounded_integer_optimization.json --out run-artifact.json
python -m unittest discover -s tests -p "test_workflow.py" -v
~~~

Python API:

~~~python
import json
from pathlib import Path
from imia.workflow import run_problem, save_artifact

problem = json.loads(Path("examples/bounded_integer_optimization.json").read_text())
result = run_problem(problem)
save_artifact(result, "run-artifact.json")
~~~

## Output and acceptance boundary

A successful run reports VERIFIED_CANDIDATE_REQUIRES_HUMAN_REVIEW. This means the candidate satisfies the encoded bounds and constraints and its objective was recomputed. It does not mean the model is appropriate, the input data is accurate, the constraints reflect reality, or the result is scientifically valid. The optimum is only optimal over the finite search space actually encoded.

A no-solution case is reported as NO_FEASIBLE_SOLUTION with verification status INFEASIBLE; it is not silently converted into a candidate.

## Why this increment is needed

The repository already contains scientific-system contracts, graph comparison, heuristic gap analysis, bounded hypothesis templates, evidence references, unit checks, typed observations, domain metadata adapters, and uncertainty/calibration records. Those are useful foundations, but components alone do not demonstrate that a user can complete a reproducible task.

The vertical slice connects the stages into an executable workflow. It demonstrates how an input becomes a structured representation, why a method was selected, how a candidate was generated, what checks were independently repeated, which limitations remain, and how the result can be inspected after the process ends.

Without this integration, users can run isolated modules but cannot establish a reliable, inspectable path from problem registration to candidate, verification, and preserved evidence. The bounded optimizer is deliberately selected because its finite search space permits deterministic tests and transparent verification.

## Security and scientific limits

- No arbitrary code, external tools, experiments, or model-generated executable content is run.
- The local JSON artifact is not encrypted, access-controlled, signed, or WORM-protected.
- The hash-linked audit chain detects accidental or unsophisticated edits only if the trusted head digest is retained separately; an attacker able to rewrite the whole artifact can recompute hashes.
- The verifier checks the encoded mathematical problem, not the correctness of the formulation or scientific assumptions.
- This workflow is not suitable for clinical, safety-critical, financial, or operational decisions without domain-specific validation and human authorization.
