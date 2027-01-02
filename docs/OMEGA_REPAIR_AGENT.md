# IMIA Ω∞ PR Repair Agent — first increment

## Purpose and boundary
A fail-closed, read-only controller for repository-grounded PR repair. It inspects
PR metadata and check runs, binds evidence to the exact head SHA, classifies the
result, and emits next actions. This increment does not yet implement LLM patch
generation, causal experiments, sandboxed writes, multi-agent review, or proofs.

## Run
Requirements: Python 3.10+ and authenticated GitHub CLI (gh auth status).

~~~bash
python tools/omega_repair_agent.py OWNER/REPO 1308
python tools/omega_repair_agent.py OWNER/REPO 1308 --output mission-report.json
~~~

Read endpoints only:
- GET /repos/{owner}/{repo}/pulls/{number}
- GET /repos/{owner}/{repo}/commits/{head_sha}/check-runs

No file writes, pushes, approvals, merges, releases, or permission changes.

## Governed process
1. Mission lock: repository, PR, base/head SHA, mission ID, budgets.
2. Ω∞-RECON: inspect PR metadata, diff, changed files, ancestry, workflows and logs.
3. TGA-Ω/UEM-Ω: map components, dependencies, eventualities, unknowns and acceptance obligations.
4. Ω∞-CA: retain competing root-cause hypotheses and design discriminating experiments.
5. Ω∞-EX: declare a finite search domain; ledger passed, failed, excluded, inconclusive and unvisited states.
6. Ω∞-RO: compare candidate repairs for correctness, scope and regression risk.
7. Sandboxed repair: dedicated branch, minimal patch, regression test; never weaken tests to manufacture green CI.
8. Ω∞-ADV/FC: independent challenge and explicit invariants/proof obligations.
9. Ω∞-VAL: targeted tests, full relevant suites, build/formal checks and exact-head CI.
10. TECT-X: ACCEPT, REJECT, REVALIDATE, ESCALATE, BLOCKED or INCONCLUSIVE with reasons.
11. Human governance: explicit human approval before merge or release.

## Mandatory invariants
- Any head SHA change invalidates prior validation evidence.
- Missing checks are not passes; pending checks are INCONCLUSIVE.
- Generated reasoning is a hypothesis, not independent verification.
- Software tests do not prove mathematical claims beyond their stated scope.
- Preserve logs, patch provenance, rejected hypotheses, search coverage and rollback.
- No autonomous merge or release.

## Next increments
Durable SQLite ledger/checkpoints; workflow/job-log ingestion and required-check
policy; structured planner and candidate-patch interface; isolated executor with
command/path/time/network/resource budgets; independent adversarial reviewer;
claim/evidence graph; bounded exploration and deterministic replay.

## Acceptance boundary
CLI ACCEPT means only that every check run it observed is completed with an
accepted conclusion and attached to the current head SHA. It does not establish
that repository branch protection requires every relevant check, that the patch
is independently reviewed, or that a theorem is proven. Human authorization
remains a separate mandatory gate.
