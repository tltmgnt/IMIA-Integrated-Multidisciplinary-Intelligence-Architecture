# IMIA Milestone 233 — Six-Campaign Research Execution and Results Engine

## Manual continuation
After this PR is reviewed and merged, run from the repository root:

```python
from dataclasses import asdict
import json
from pathlib import Path
from imia.six_campaign_research_execution_233 import run_six_campaign_research_cycle, validate_research_cycle_results
cycle = run_six_campaign_research_cycle(run_id="manual-cycle-001", operation_limit_per_campaign=10000)
assert validate_research_cycle_results(cycle)
Path("research-results").mkdir(exist_ok=True)
Path("research-results/manual-cycle-001.json").write_text(json.dumps(asdict(cycle), indent=2, sort_keys=True), encoding="utf-8")
print(json.dumps(asdict(cycle), indent=2, sort_keys=True))
```

Repeat with a fresh unique run_id for each manual cycle. Keep each JSON artifact for comparison and later independent review. A fixed created_at can be supplied for deterministic regression tests.

## Bounded computational probes
- Riemann: partial sum of the convergent Dirichlet series at s=2 and truncation gap against pi²/6. Not nontrivial-zero computation.
- P vs NP: exhaustive truth-table evaluation of one fixed three-variable CNF. No general complexity lower bound.
- Navier–Stokes: periodic 1-D heat-equation finite-difference probe. Not a Navier–Stokes solver.
- Yang–Mills: finite compact U(1) single-plaquette toy-action scan. Not four-dimensional non-Abelian Yang–Mills.
- Birch–Swinnerton-Dyer: exact point counts for y²=x³−x over small prime fields. Does not establish rank or BSD.
- Hodge: exact rational rank of a synthetic matrix. Not an algebraic-cycle computation.

## Outputs
Each dossier includes computed output, parameters, operation count, limitations, status, and SHA-256 digest. All six campaigns remain represented, including failed probes. Results are UNVERIFIED; independent reproduction is NOT_SUBMITTED.

## Integrity
Built-in probes use bounded Python standard-library calculations; no shell, network, dynamic evaluation, or arbitrary user code. Hashes detect accidental changes but do not authenticate identities or external artifacts. No external resources are allocated. Proof remains NOT_VERIFIED; theorem resolution remains NOT_ASSESSED; claim_state_mutated=False. These are exploratory computations, not Millennium Problem solutions.
