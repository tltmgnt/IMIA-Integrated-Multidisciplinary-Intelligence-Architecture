# IMIA Ω Hands-on Tutorials and Verification Examples

**Purpose:** give new users a repeatable path from installation to an auditable bounded computational result.

> Follow the current README. Commands and interfaces can change. These are teaching patterns; do not infer an optional integration exists unless it is present in the checkout.

## Tutorial 1 — Establish a software baseline

The currently documented development path is:

    python -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest

On Windows, use the platform-appropriate activation command.

Record the repository commit, Python version, operating system, exact command, exit status, test count, skips, and warnings. Do not claim all tests pass if only a subset ran.

## Tutorial 2 — Validate a scientific-system input

The README documents:

    imia validate examples/biology_observed.json

Inspect required fields, identifiers, domain metadata, quantities and units, evidence references, malformed values, and warnings.

Passing validation means the input satisfies implemented structural and declared validation rules. It does not establish that observations are true, representative, calibrated, or causal.

## Tutorial 3 — Compare observed and target states

The README documents:

    imia analyze examples/biology_observed.json examples/biology_target.json --out report.json

Review the report:
1. What are the observed and target states?
2. Which structural elements differ?
3. Which differences are measured, inferred, or specified?
4. Which missing links require evidence?
5. Could another representation change the result?

Deliverable: a gap register with evidence, uncertainty, and a proposed test for each gap.

## Tutorial 4 — Run bounded integer optimization

The README documents:

    imia solve examples/bounded_integer_optimization.json --out run-artifact.json

The described implementation uses exhaustive enumeration for finite bounded integer variables and linear integer objectives and constraints, subject to a configurable state budget.

Record variable domains, bounds, objective, constraints, states considered, state budget, termination status, feasibility, objective value, and artifact digest where available.

An optimum is scoped to the encoded finite problem and the implementation's completeness conditions. It is not an unrestricted optimization theorem.

## Tutorial 5 — Reproduce a computational experiment

The README documents this API pattern:

    from imia.experiment import create_experiment_record, replay_experiment

    record = create_experiment_record(problem, max_states=100_000)
    replay = replay_experiment(record)
    assert replay["valid"] and replay["reproduced"]

Inspect current implementation and tests before adapting the example. Interpret replay against its exact contract: retained record and artifact digests, event sequence, environment, and re-executed bounded workflow.

Replay does not reproduce a laboratory experiment, validate external measurements, or establish independence of the original operator.

## Tutorial 6 — Design a counterexample test

1. State the exact domain and assumptions.
2. Write the claim with explicit quantifiers.
3. Identify empty, singleton, maximum, minimum, degenerate, malformed, and boundary cases.
4. Generate adversarial inputs.
5. Compare with an independent oracle where possible.
6. Minimize failing examples.
7. Save inputs, outputs, environment, and explanation.
8. Determine whether the example refutes the exact claim.

A failed test may reveal an implementation defect, a false conjecture, or an invalid test oracle. Diagnose before concluding.

## Tutorial 7 — Separate evidence states

| State | Meaning | Does not mean |
|---|---|---|
| PROPOSED | Candidate claim or hypothesis | Not tested |
| EXECUTED | Specified operation ran | Not necessarily correct |
| TESTED | One or more checks ran | Not proof of generality |
| SUPPORTED_WITHIN_SCOPE | Evidence meets declared criteria in a stated domain | Not universal truth |
| FORMALLY_CHECKED | Checker accepted an encoded proposition | Not proof that encoding matches informal intent |
| REPRODUCED | Declared reproduction procedure succeeded | Not necessarily independent |
| INDEPENDENTLY_REPRODUCED | Sufficiently separate process reproduced result | Not automatic field acceptance |
| REJECTED | Evidence contradicts claim under stated conditions | Preserve scope and counterexample |
| INCONCLUSIVE | Evidence does not discriminate | Not support for either side |

Projects must define transition criteria and prevent unsupported promotions.

## Tutorial 8 — Build an evidence bundle

Include the exact question and claim; scope and assumptions; source data identifiers and licenses; code commit and dependencies; method and configuration; environment; commands and logs; output artifacts and digests; validation and test results; counterexamples and negative results; reviewer notes; limitations and uncertainty.

A digest detects changes relative to a recorded digest. It does not prove creator identity, trusted time, source-data truth, or analytical validity.

## Tutorial 9 — Review a formal proof artifact

If a proof-assistant integration is present:
1. Read the formal statement, definitions, and imports.
2. Pin toolchain and dependency versions.
3. Run the documented proof-check command.
4. Inspect axioms, admitted obligations, and external oracles.
5. Compare the formal proposition with the intended informal claim.
6. Request independent mathematical review.

A successful build establishes acceptance by the configured checker for the exact artifact and environment. It does not independently establish novelty or semantic fidelity.

## Tutorial 10 — Produce a research report

1. Abstract and research question
2. Scope, assumptions, and definitions
3. Related work and source evaluation
4. System representation and gap register
5. Hypotheses and alternatives
6. Method and rationale
7. Data and provenance
8. Software and environment
9. Execution and results
10. Verification and counterexamples
11. Uncertainty and limitations
12. Conclusions with bounded claim language
13. Reproduction instructions
14. Next research question

## Troubleshooting

| Symptom | First checks |
|---|---|
| Installation fails | Python version, environment activation, package metadata, dependency resolution |
| CLI command unavailable | Editable install and entry-point configuration |
| Input rejected | Required fields, types, units, identifiers, schema version |
| Solver exceeds budget | Variable bounds and state-space size; do not silently raise limits |
| Replay fails | Artifact digests, configuration, commit, event sequence |
| Test differs across runs | Seeds, environment, nondeterminism, external dependencies |
| Proof build fails | Toolchain pin, imports, definitions, compatibility |
| Scientific conclusion disputed | Domain assumptions, measurement validity, provenance, independent evidence |

**Operational rule:** record exactly what ran, what passed, what failed, and what remains untested.
