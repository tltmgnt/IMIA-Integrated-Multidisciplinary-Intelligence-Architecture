# Millennium Problem-Specific Formalization Engine

## Purpose

The formalization engine creates a consistent, machine-readable starting package for each of the six non-Poincaré Millennium research tracks. It separates mathematical-object identification from open research targets and makes the source-review boundary explicit.

It is a research-structuring component, not an automated theorem prover and not a claim that any Millennium problem has been solved.

## Package contents

Each package contains:

- Mathematical objects: discipline-specific objects with stable IDs and orientation-level descriptions.
- Research target: the current IMIA registry target statement, preserved verbatim for traceability.
- Assumptions: initially empty; assumptions must be explicitly stated, sourced, and reviewed.
- Prerequisite targets: initially empty; dependency edges must be researcher-declared and justified.
- Formalization status: objects remain NOT_FORMALIZED; the main target remains OPEN_RESEARCH_TARGET.
- Source status: OFFICIAL_STATEMENT_NOT_YET_FROZEN until the exact current Clay statement is reviewed and attached.

## Use

~~~bash
python -m imia.millennium_formalization list
python -m imia.millennium_formalization show riemann-hypothesis
python -m imia.millennium_formalization show navier-stokes
python -m imia.millennium_formalization show yang-mills-mass-gap
python -m imia.millennium_formalization show hodge-conjecture
python -m imia.millennium_formalization show birch-swinnerton-dyer
python -m imia.millennium_formalization show p-vs-np
~~~

Python API:

~~~python
from imia.millennium_formalization import (
    list_formalizations, get_formalization, validate_formalization,
)
for package in list_formalizations():
    assert validate_formalization(package) == []
print(get_formalization("riemann-hypothesis").to_dict())
~~~

## Governance and scientific limits

1. Object descriptions are not complete mathematical definitions.
2. Inherited target statements are draft anchors, not substitutes for exact official Clay problem statements.
3. No assumptions or theorem dependencies are invented. Researchers must add them with citations and rationale.
4. No Lean declarations are generated and no target is marked formalized or proved.
5. A future Lean encoding must cite source definitions, expose all hypotheses and imports, compile under the pinned toolchain, and undergo statement-fidelity review.
6. Finite computation, numerical exploration, and successful compilation of auxiliary lemmas do not prove a universal Millennium statement.

## Next engineering gate

The next gate is a source-reviewed definition registry: attach the official problem statement and authoritative references, then decompose each target into independently reviewable lemmas with explicit assumptions and dependency edges. Only after that should selected lemmas be translated into Lean/Mathlib.
