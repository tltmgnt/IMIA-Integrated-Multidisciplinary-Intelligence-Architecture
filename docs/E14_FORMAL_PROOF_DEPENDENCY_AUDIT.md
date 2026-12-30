# E14 — Formal Proof Dependency Auditing and Independent Lean Verification

## Status

**PROPOSED / UNDER REVIEW.** This document defines the acceptance contract and staged implementation plan. It is not evidence that an audit tool exists or that any proof has been independently reviewed.

## Objective

Create a reproducible, commit-bound inventory of the formal assumptions and dependencies used by selected IMIA Lean declarations. The audit must distinguish source-level indicators from kernel-checked declaration metadata and must never label a proof trustworthy merely because a text scan finds no suspicious keywords.

## Scope

The first target is the Lean library under `formal/lean`, beginning with the IMIA root module and the D11-R05 finite-window circuit-layer declarations. The audit is descriptive and evidence-producing; it does not decide whether a theorem is mathematically meaningful or whether its statement matches an informal research claim.

## Required evidence layers

1. **Source inventory:** enumerate Lean files, module names, imports, and source SHA-256 hashes at the exact repository commit.
2. **Declaration inventory:** use Lean environment metadata or a version-pinned Lean tool to enumerate declarations and their kinds. Record theorem/opaque/definition/instance classifications where the API makes them available.
3. **Axiom/dependency closure:** for each selected theorem, extract the transitive constant dependencies and identify axioms in the environment, including standard trusted axioms such as classical choice/propositional extensionality where applicable. Report the dependency closure, not just textual occurrences.
4. **Source indicators:** separately flag `sorry`, `admit`, `axiom`, `opaque`, `noncomputable`, and unsafe constructs. These are triage indicators, not proof-validity verdicts. In particular, `noncomputable` is not itself a proof gap.
5. **Build evidence:** record the exact Lean toolchain, Lake manifest/dependency revisions, command, exit status, and complete log digest.
6. **Statement review:** preserve the exact theorem statement and assumptions for human review. A successful kernel check proves the encoded proposition under its encoded assumptions; it does not establish that the proposition captures the intended real-world or complexity-theoretic claim.

## Architecture and language boundaries

- **Lean:** authoritative source for theorem elaboration, environment inspection, declaration dependency queries, and kernel checking.
- **Rust:** primary executable audit orchestrator, manifest validation, deterministic hashing, process isolation, and report generation.
- **Python:** permitted only for thin adapters or independent reference checks; not the authority for Lean proof validity.
- **C++:** optional independent manifest/hash verifier, not a substitute for Lean's kernel.

The implementation must not infer transitive theorem dependencies using regular expressions. Source scanning may provide warnings only. Prefer a small Lean-side exporter using supported environment APIs, with a pinned toolchain and tests against known declarations.

## Proposed report schema

Each audit report must include:

- repository, branch, exact commit SHA, and baseline SHA;
- Lean toolchain and Lake dependency/manifest identity;
- source file inventory and hashes;
- selected declarations and exact pretty-printed types/statements;
- direct and transitive constant dependencies;
- discovered axioms and their provenance;
- source-level warning indicators, clearly separated from kernel metadata;
- build command, exit status, log digest, and artifact reference;
- exclusions, unresolved declarations, extraction errors, and pagination/truncation status;
- reviewer identity/role and review outcome, or `NOT REVIEWED`.

Missing data must be `UNKNOWN`, `NOT AVAILABLE`, or `NOT RUN`; it must never be silently interpreted as an empty dependency set.

## Acceptance criteria

- [ ] Deterministic inventory for a fixed commit and toolchain.
- [ ] Lean-side extraction reports a known test theorem's direct/transitive dependencies.
- [ ] A test fixture containing an explicit axiom is detected through environment metadata.
- [ ] A test fixture containing a theorem depending on that axiom reports the axiom in its transitive dependency closure.
- [ ] A `noncomputable` definition is reported as such without being classified as an admitted theorem or axiom.
- [ ] Source text in comments/strings does not create false declaration-level axiom findings.
- [ ] Extraction failure, missing dependency metadata, and failed Lean builds fail closed as incomplete evidence.
- [ ] Rust validates the report schema and verifies source/log digests.
- [ ] CI runs the audit on a pinned Lean toolchain and uploads the report and full logs.
- [ ] A second clean environment reproduces the report or explains deterministic differences.
- [ ] Human review checks statement fidelity and assumptions before any claim is promoted.

## Non-goals

- Proving P versus NP or any other open problem.
- Declaring all axioms invalid or treating all noncomputable definitions as suspicious.
- Replacing Lean's kernel with a text scanner or external solver.
- Automatically certifying the truth or relevance of theorem statements.
- Promoting a claim based solely on a successful build or an agent-generated report.

## Staged implementation

1. **Inventory baseline:** pin the current Lean toolchain and Lake dependency state; identify supported Lean environment APIs.
2. **Lean exporter prototype:** export declaration names, types, direct dependencies, transitive dependencies, and axioms for a controlled fixture.
3. **Rust auditor:** invoke the pinned exporter, hash inputs/outputs, validate completeness, and emit a versioned JSON report.
4. **Adversarial fixtures:** test explicit axioms, transitive axiom use, noncomputable declarations, comments/strings, missing modules, and extractor failures.
5. **Repository integration:** audit the selected D11-R05 declarations and the IMIA root module in CI.
6. **Independent reproduction:** repeat on a clean runner and compare canonicalized reports.
7. **Human review:** assess theorem statement fidelity, assumptions, and limitations.

## E14 declaration-to-source provenance implementation slice

The exporter now emits the originating Lean module for each selected declaration
using Lean environment module-index metadata (falling back to the current
compilation module only when the declaration is local). The Rust verifier maps
the dotted module name to its expected `.lean` path and requires that path to
exist in the commit-bound source inventory before accepting the exporter log.

The exporter emits Lean-native declaration and selection ranges. The Rust
verifier reconstructs both slices from the commit-bound source bytes and
rejects invalid UTF-8, out-of-bounds coordinates, reversed ranges, missing
files, and byte/hash mismatches. Lean line numbers are 1-based; columns count
Unicode scalar values, not UTF-8 bytes or UTF-16 code units.

These checks bind exporter records to source files and source ranges. They do
not authenticate the CI log/artifact or prove that the exporter honestly
emitted the metadata. A clean-runner reproduction and authenticated artifact
provenance remain separate assurance tasks.

## E14 exact declaration statement capture

The exporter emits the Lean pretty-printed type of each selected declaration
as a required `type` field. Pretty-printed types are review inputs, not proof
that the encoded statement matches an informal research claim.

## E14 declaration-kind and binder regression fixtures

Controlled fixtures cover a direct axiom, a theorem whose transitive closure
reaches that axiom, a quantified theorem with a natural-number binder, and a
noncomputable definition. They exercise exporter metadata and do not constitute
a repository-wide declaration audit.

## E14.3 — aggregate declaration inventory (implementation under CI review)

The repository audit driver imports the `IMIA` aggregate module and invokes
`#imia_deps_all`. The Lean command enumerates environment constants whose
originating module belongs to the IMIA namespace, excluding the exporter and
audit-driver modules. It emits one ordinary dependency record per declaration
with source-range metadata, plus an explicit scope summary containing the
candidate count, exported count, skipped-without-range count, and discovered
modules.

The workflow checks that declaration names are unique, every direct import in
`IMIA.lean` is represented in the discovered module set, the exported record
modules match the scope summary, no declarations were skipped for missing
source ranges, and no dependency closure contains unresolved names. It then
runs the existing Rust source-inventory and source-slice verifier against the
full declaration log.

This is bounded to the IMIA aggregate import graph, not every Lean file in the
repository or every Mathlib declaration. The scope summary is an auditable
coverage boundary. The workflow does not promote a theorem, assess statement
fidelity, or establish independent reproduction. Any source-range omissions
or unsupported imported-module declarations must be surfaced as failures,
not interpreted as an empty audit.
