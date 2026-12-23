# IMIA Topological Intelligence Core (TIC)

This document describes the additive TIC implementation. It extends the
existing target-relative graph analysis with stable gap records, configurable
gap scoring, explicit evidence and uncertainty coverage, a non-executing
resolution plan, and finite simplicial homology diagnostics.

## Implemented

- Stable records for missing/unexpected nodes and edges, plus constraint mismatches.
- Configurable 0-100 Gap Severity Index with weights validated to sum to one.
- Separate topology, constraint, evidence-deficiency, uncertainty and
  dependency-impact components.
- Explicit evidence states: unknown, linked and contradictory.
- Explicit unknown uncertainty/dependency states rather than fabricated values.
- Non-executing research plans with evidence, hypothesis, computation, formal
  verification and independent validation steps.
- Finite abstract simplicial-complex validation and Betti numbers over GF(2).
- Persistent homology for explicitly supplied finite filtered simplicial
  complexes, using deterministic boundary-matrix column reduction over GF(2).
- Exact bottleneck distance between persistence diagrams, including diagonal
  matching for finite classes and dimension-aware essential-class handling.
- Optional conservative uncertainty bounds from supplied per-interval L-infinity
  coordinate-error radii; absent uncertainty remains explicitly unknown.
- Integration into `run_analysis`, preserving the existing gap report and
  hypothesis output while adding TIC report and plan fields.

## GSI

`GSI = 100 * (wT*T + wC*C + wE*E + wU*U + wD*D)`

Default provisional weights: T=0.30, C=0.20, E=0.20, U=0.15, D=0.15.
Every component is normalized to [0, 1]. Weights must be finite, non-negative
and sum to one.

- T measures symmetric target-relative structural discrepancy.
- C measures target constraint-status mismatches.
- E measures gaps without non-contradicted linked supporting evidence.
  Contradictory evidence is reported separately and does not count as support.
- U averages supplied per-gap uncertainty. Unknown uncertainty is conservatively
  scored as 1.0 and separately counted.
- D averages supplied normalized downstream impact. Unknown impact is scored
  as 0.0 and separately counted to avoid inventing dependency relations.

This is a prioritization heuristic, not a probability, confidence score,
universal scientific distance, or cross-domain calibrated metric. The target
must be explicitly supplied. A missing target edge does not prove that the
relationship exists in nature.

## API

```python
from imia.tic import (
    GapWeights, analyze_topological_gaps, build_gap_resolution_plan,
    simplicial_betti_numbers, persistent_homology, vietoris_rips_filtration,
)
report = analyze_topological_gaps(observed, target)
plan = build_gap_resolution_plan(report)  # plans only; executes nothing

# A filled triangle appears at filtration 2.0 and kills its H1 class.
persistence = persistent_homology([
    (("a",), 0.0), (("b",), 0.0), (("c",), 0.0),
    (("a", "b"), 1.0), (("b", "c"), 1.0), (("a", "c"), 1.0),
    (("a", "b", "c"), 2.0),
])
```

Optional evidence_refs, contradictory_evidence_refs, uncertainty and
dependency_impact mappings are keyed by stable gap ID. Numeric inputs must
be in [0, 1].

`simplicial_betti_numbers` requires a face-closed finite abstract simplicial
complex. It computes ordinary homology over GF(2).

`vietoris_rips_filtration` constructs a finite filtration from a point cloud.
It uses Euclidean or Manhattan distance, input-order vertex IDs, and the maximum
pairwise distance as each simplex's birth value. `max_dimension=None` permits
all dimensions through n-1; an integer dimension is an explicit mathematical
truncation and is reported as `dimension_truncated`. The edge threshold defines
the filtration range, not a resource budget. Configurable resource guards cover
points, pairwise distances, candidate simplices, and emitted simplices. Any
exceeded guard raises `ValueError` before a partial result is returned; setting
a guard to `None` disables that guard and transfers resource responsibility to
the caller. Output includes effective dimension, candidate counts, guard
settings, and `computation_complete`. Results pass directly to
`persistent_homology`. This deterministic reference enumerator is not an
optimized point-cloud backend; metric and scale selection remain domain decisions.

`persistent_homology` accepts a sequence of (simplex, filtration_value)
pairs. Every non-empty face must be present, and its filtration value must
not exceed the coface's. It returns persistence intervals using the
[birth, death) convention; a null death denotes an essential class. It
computes standard finite filtered-complex persistence over GF(2), not a
scalable optimized backend.
The current implementation is intended for small/medium reference fixtures.
It does not infer an appropriate filtration from scientific data.

## Boundaries

TIC never changes claim states, accepts hypotheses, establishes causality,
authenticates evidence, validates experimental truth, runs laboratory
experiments, or executes arbitrary code. Formal verification remains with
IMIA's existing formal verification subsystem and review policy.

## Not yet implemented

Optimized large-scale persistence backends, calibrated domain-specific scoring, source authentication,
cross-domain semantic mappings, causal inference, autonomous research execution,
and physical laboratory integration remain future work.


## Persistence diagram comparison

`compare_persistence_diagrams(left_report, right_report)` accepts the interval
reports produced by `persistent_homology` and computes the exact bottleneck
distance in the L-infinity metric, separately by homological dimension and then
taking the maximum across dimensions. Finite points may match the diagonal at
half their persistence. Essential classes cannot match the diagonal; they must
match essential classes in the same dimension, and unequal essential counts
produce an infinite mathematical distance, encoded as `distance: null` with `distance_status: "infinite"` for JSON compatibility.

Optional `uncertainty_left` and `uncertainty_right` sequences align with each
report's interval order. Each value is a conservative L-infinity coordinate
error radius. When both are provided, the report gives a conservative lower
and upper bound on the bottleneck distance using the sum of the largest radii
from each diagram. These are deterministic error bounds, not statistical
confidence intervals. If either sequence is absent, uncertainty is reported
as unknown rather than assumed to be zero.


## Persistence stability and observed-to-target discrepancy

`analyze_persistence_stability(reference_report, perturbation_reports, *, target_report=None)`
compares a baseline persistence diagram with caller-supplied diagrams recomputed
under controlled perturbations. It reports finite-ensemble minimum, maximum,
and mean bottleneck distance, preserving infinite distances caused by essential-
class count mismatch. When `target_report` is supplied, it also summarizes
perturbed observed-to-target distances and their absolute shift from the baseline.
The helper does not create perturbations or choose their distribution; callers
must document the perturbation model and magnitude. These are empirical
sensitivity summaries, not probabilities, confidence intervals, or a stability
theorem for arbitrary data perturbations. Small observed shifts indicate only
insensitivity within the supplied ensemble and declared metric/filtration choices.


### Independent finite-reference validation

The persistence-diagram bottleneck matcher is checked on small diagrams against
an exhaustive assignment oracle that enumerates all augmented matchings, rather
than reusing the production threshold-search implementation. A separate
Vietoris-Rips fixture moves each point by at most \(\epsilon\) in Euclidean
norm and checks the finite-filtration bound \(d_B(D(X),D(Y)) \leq 2\epsilon\).
For the same indexed point cloud, the reverse triangle inequality bounds every
pairwise-distance change by \(2\epsilon\); simplex entry times are maxima of
those distances, so their changes obey the same bound. This is a finite fixture
regression test, not a substitute for a general theorem proof or broad randomized
validation. The filtration threshold is chosen above all pairwise distances so
the compared complexes share the full simplex set.



## Theorem-backed Vietoris-Rips perturbation bound

`vietoris_rips_stability_bound(reference_points, perturbed_points)` computes
the maximum Euclidean displacement `epsilon` under the explicit same-index
point correspondence and returns the deterministic upper bound
`d_B <= 2*epsilon`. For each paired point movement bounded by epsilon, the
reverse triangle inequality bounds every pairwise-distance change by
`2*epsilon`. A Vietoris-Rips simplex enters at the maximum of its edge
lengths, so the filtration functions on the common labelled simplex set
differ in sup norm by at most `2*epsilon`. The algebraic stability theorem
for persistence then gives the bottleneck bound in every homological
dimension.

The guarantee assumes Euclidean distance, equal point counts and coordinate
dimensions, the same indexed correspondence, a full Vietoris-Rips filtration
(no edge-threshold truncation), no homological-dimension truncation, and the
same coefficient field. The function returns a bound only; it does not
compute diagrams or establish scientific truth. It does not apply unchanged
to Manhattan metrics, independently sampled clouds without a supplied
correspondence, or truncated filtrations.



### Four-dimensional analytic reference fixture

A dependency-free regression fixture uses five points in \(\mathbb{R}^4\): the
origin and the four standard basis vectors. Their pairwise distances are
exactly 1 or \(\sqrt{2}\), so the full Rips complex at the maximum scale is a
4-simplex with 31 non-empty faces (5 vertices, 10 edges, 10 triangles,
5 tetrahedra and 1 4-simplex). At scale 1 the complex is a connected star.
Over GF(2), the resulting persistence therefore has five H0 births at zero,
four H0 deaths at scale 1, one essential H0 class, and no positive-dimensional
classes. This analytic fixture exercises the full-dimensional enumerator and
persistence reducer beyond dimension 3. It is an exact small reference case,
not an external-library cross-check or a scalability benchmark.


### Independent GUDHI cross-check

An optional test-only extra, `topology-test`, installs GUDHI without adding
it to the runtime dependency set. A dedicated CI job compares every simplex
and filtration value from small Euclidean Vietoris-Rips fixtures against
GUDHI's independent Rips-complex implementation, then compares all positive
persistence intervals over GF(2). The fixtures include a square (with a
nontrivial H1 interval) and a full four-dimensional simplex. Diagram equality
is restricted to dimensions below the highest simplex dimension actually
present in the finite complex. Classes in that realized top dimension have no
higher-dimensional cofaces available to kill them, so a complex can report
artificial essential top-dimensional classes that GUDHI omits from its
persistence output. The realized dimension can be lower than the requested
truncation when an edge cutoff prevents higher-dimensional simplices from
entering the filtration. Zero-length
intervals are also excluded because tied filtration values can yield
implementation-dependent zero bars; the complete filtration itself is still
compared. This cross-check validates these finite fixtures only,
not large-scale performance or arbitrary scientific models.


### Randomized and adversarial GUDHI fixtures

The optional GUDHI test job also cross-checks 24 deterministically seeded,
small Euclidean point clouds in two and three coordinate dimensions. The
fixtures use a bounded rational coordinate grid, intentionally including both
tied and non-generic configurations. Four additional adversarial cases cover
coincident points (zero-length edges), collinear points, an edge cutoff exactly
equal to the square's side length, and symmetric tied distances. For each case,
the complete simplex/filtration map is compared and positive persistence bars
over GF(2) are checked in dimensions below the highest simplex dimension
actually present (which may be lower than the requested dimension cap).
These tests broaden finite reference coverage; they are not a scalability
benchmark, do not validate Manhattan distance, and do not establish correctness
for arbitrary point clouds or scientific interpretations.



### Independent Manhattan-metric reference validation

GUDHI's `RipsComplex` constructs Euclidean Rips filtrations, so it is not
used as a false independent Manhattan implementation. Instead, the optional
GUDHI test suite builds a separate L1 reference filtration by directly
enumerating bounded simplices and assigning each the maximum pairwise
Manhattan distance. It inserts that filtration into GUDHI's generic
`SimplexTree` and independently compares both the complete filtration map
and positive GF(2) persistence intervals with TIC. The fixtures include
hand-constructed symmetric configurations and seeded randomized clouds of up
to 10 points in two or three coordinate dimensions, with both finite and
complete edge ranges. As with the Euclidean comparisons, zero-length bars are
excluded from diagram equality and classes in the highest realized simplex
dimension are omitted to match GUDHI's default persistence convention.
This is a bounded independent reference check, not a performance benchmark
or validation of arbitrary scientific models.


## Reproducible runtime and memory benchmarks

The opt-in benchmark script `benchmarks/benchmark_tic.py` measures the bounded
reference Vietoris–Rips builder, GF(2) persistence reduction, and their combined
pipeline on deterministic point clouds. Run it from the repository root:

```bash
python benchmarks/benchmark_tic.py --repeats 5 --sizes 6 8 10 12 --output benchmark-results.json
```

The JSON report records the Python/runtime and platform metadata, deterministic
seed, workload dimensions, filtration size, wall-clock minimum/median/maximum,
and `tracemalloc` peak Python allocation measurements. One warm-up is performed
before timed repetitions. The benchmark uses an explicit full edge threshold,
a dimension cap of two, and bounded resource budgets so that the reference
implementation is not accidentally driven into unbounded combinatorial growth.

These are descriptive, machine-specific measurements—not CI pass/fail thresholds,
portable performance guarantees, or evidence that one backend is universally
faster. `tracemalloc` does not capture all native allocations. Compare reports
from the same environment and workload; collect repeated runs before choosing
optimization targets. The benchmark does not alter runtime dependencies and is
not run as part of the normal correctness suite.


A manually dispatched GitHub Actions workflow, `.github/workflows/tic-benchmarks.yml`, runs
this same benchmark on Linux and Windows with Python 3.11 and uploads each raw
JSON report as a workflow artifact. It is intentionally separate from normal
pull-request CI; dispatch it from the Actions tab when collecting a baseline.
The script's `--output` option writes the exact JSON report to a file while
continuing to print it to stdout.


## TIC profiling harness

The separate opt-in `benchmarks/profile_tic.py` script uses Python's
`cProfile` to report the top functions by cumulative time for filtration
construction, persistence reduction, and the combined pipeline:

```bash
python benchmarks/profile_tic.py --sizes 8 10 --dimensions 2 3 --output tic-profile.json
```

Profiling is deliberately separate from `benchmark_tic.py`: profiler
instrumentation changes execution cost, so cProfile timings must not be
compared with unprofiled benchmark timings or treated as performance baselines.
The JSON report includes environment/workload metadata, per-stage call counts,
profiled time, and the top 25 cumulative-time functions. Use rankings to guide
further investigation, not as evidence by themselves that an optimization is
needed. A CLI regression test exercises both the benchmark's combined stage and
the profiling report.



## Comparing TIC benchmark artifacts

`benchmarks/compare_tic_benchmarks.py` validates and compares two raw
benchmark JSON reports without silently pairing different workloads:

```bash
python benchmarks/compare_tic_benchmarks.py baseline.json candidate.json --output comparison.json
```

The comparator requires the same benchmark format, seed, warm-up policy, clock,
workload definition, resource budgets, and exact set of workload cases. It
reports candidate/baseline median runtime and `tracemalloc` memory
ratios for each stage. It preserves both environment signatures and explicitly
flags when Python, platform, or processor metadata differ; it does not attempt
to normalize cross-machine timing. A zero baseline memory measurement produces
an undefined ratio rather than division by zero. Invalid, missing, non-finite,
or duplicate workload measurements fail closed.

Ratios below 1.0 mean the candidate recorded a lower median measurement. They
are descriptive comparisons, not causal attribution, statistical significance,
or portable performance guarantees. `tracemalloc` still excludes native
allocations. The comparator does not infer an optimization or change runtime
behavior.


The benchmark now preserves every timed repetition as raw per-stage samples
alongside the existing min/median/max summaries. The comparator validates that
sample count matches the declared repeat count and reports sample counts plus
median absolute deviation (MAD) for runtime and traced memory when both reports
contain raw samples. MAD is a robust descriptive dispersion statistic; it is
not a confidence interval or a test of statistical significance. Older reports
without raw samples remain comparable for their medians, with dispersion marked
unavailable rather than inferred.


The report loader also checks internal sample integrity: when raw repetitions
are present, runtime minimum/median/maximum and traced-memory median/maximum
must agree with the individual samples (within a tight floating-point tolerance
for runtime). If methodology-level repeat metadata is present, it must agree
with each stage's declared repeat count. This prevents stale or manually edited
summary fields from silently overriding the underlying measurements. Legacy
reports without raw samples retain their prior summary-only validation path.


Each benchmark case now records its effective deterministic random seed
explicitly, in addition to the report-level base seed. The comparator verifies
that the case seed matches the documented derivation
`base_seed + point_count * 101 + coordinate_dimension` and includes it in
workload matching. Older v1 reports without a per-case seed remain readable:
the comparator derives and validates the same value from their recorded
metadata. This makes each point-cloud fixture directly reproducible and
prevents two different random inputs from being paired as the same workload.


### Benchmark source-revision provenance

Each new `benchmark_tic.py` report records a top-level `source_revision` string.
The CLI accepts `--source-revision`; when omitted it uses `GITHUB_SHA` when
available and otherwise records `unknown`. The manually dispatched Linux/Windows
workflow passes the checked-out GitHub commit explicitly. The artifact comparator
preserves baseline and candidate revisions side by side rather than requiring
them to match, because comparing different source revisions is the purpose of a
regression measurement. Older v1 reports without this optional field remain
comparable and are labelled as lacking revision metadata. A revision identifies
the source snapshot, not the full build environment or an attestation of artifact
integrity.


### Scheduled benchmark baseline collection

The TIC benchmark artifact workflow runs weekly on the default branch as well as
on manual dispatch. Each scheduled run captures bounded deterministic workloads
on GitHub-hosted Ubuntu and Windows runners, records the triggering commit
revision, and uploads raw JSON reports with 90-day retention. These are recurring
hosted-runner observations, not a controlled hardware benchmark: runner hardware
and contention can vary between runs. Compare reports only with matching workload
and methodology, inspect environment signatures, and treat ratios as descriptive.
The first successful scheduled run is still required before baseline artifacts
can be considered collected.


### Profiling report provenance

The opt-in `benchmarks/profile_tic.py` report records a top-level `source_revision` and an explicit `case_seed` for each deterministic point cloud. The CLI accepts `--source-revision`; when omitted it uses `GITHUB_SHA` when available and otherwise records `unknown`. The effective case seed is derived from the base seed, point count, and coordinate dimension using the same rule as the runtime benchmark. This makes profile fixtures traceable to both their source snapshot and exact generated input. cProfile timings remain instrumented diagnostic data and are not comparable to unprofiled benchmark measurements.


## GSI weight-sensitivity diagnostics

`analyze_gap_weight_sensitivity(gap_report, weight_scenarios)` evaluates the
reported gaps under a caller-supplied sequence of `GapWeights`. It produces
per-scenario per-gap rankings and each gap's score and rank range across the
scenarios. The per-gap decomposition uses a binary topology indicator for
missing/unexpected nodes and edges, a binary constraint-mismatch indicator,
evidence deficiency (anything other than linked evidence), and the gap's
uncertainty/dependency values. Unknown uncertainty is treated as 1.0 and
unknown dependency impact as 0.0, matching the aggregate GSI's conservative
unknown handling.

This diagnostic does not recompute the aggregate system-level GSI and does
not identify statistically or scientifically correct weights. The caller
chooses the scenarios; ranking shifts reveal sensitivity to those choices,
not empirical calibration. The output explicitly marks
`weights_calibrated: false` and `scientific_truth_established: false`.


## Held-out evaluation of GSI priority weights

evaluate_gap_priority_weights(cases, weight_scenarios, evaluation_split="test", top_k=3) compares caller-supplied candidate weights with human-labelled gap priorities. Each case contains a unique case ID, domain, train/validation/test split, a TIC gap report, and a numeric priority for every gap (larger means more urgent). Case IDs must be disjoint across splits, and all three splits must be represented. The default scores only the test split; validation can be requested explicitly, while training data cannot be scored by this evaluator.

The report provides per-case Spearman rank correlation (average ranks for ties), deterministic top-k overlap, macro summaries, and domain-stratified summaries. Undefined Spearman values are retained as null when either ranking is constant. Macro metrics weight cases equally, not individual gaps. Top-k ties are resolved by gap ID, so the tie policy is explicit and reproducible.

This function evaluates supplied scenarios; it does not fit weights, select a winning scenario, or calibrate the GSI. A defensible workflow uses training data for any external fitting, validation data for candidate selection, and a locked final candidate evaluated on the test split once. The code cannot enforce that a caller has not repeatedly inspected the test report, so governance and dataset custody remain external responsibilities. Labels are human-priority annotations, not ground truth about scientific importance. Domain-stratified scores reveal coverage differences but do not guarantee representative sampling or cross-domain validity. Output explicitly preserves weights_calibrated=false and scientific_truth_established=false.


## Human annotation contract and inter-rater agreement

The annotation record schema is published at `schemas/tic_gap_annotation.schema.json`. Each record identifies one gap item, its domain, an anonymized annotator ID, rubric version, ordinal urgency rating (1–5), a short rationale, and optional evidence references. The versioned rubric anchors are: **1 negligible** (no material downstream effect); **2 low** (localized and readily reversible); **3 moderate** (affects interpretation or a limited downstream component); **4 high** (materially threatens a conclusion or critical dependency); **5 critical** (blocks core validity, safety, or a consequential decision). Ratings concern urgency to investigate or resolve the specified gap, not confidence that the proposed relationship is true.

Annotators should rate independently, in randomized item order, without seeing GSI scores, other annotators' ratings, or model-generated priority rankings. Provide the same target context and evidence packet to every annotator. Require a rationale and cite evidence where applicable. Use practice items outside the evaluation set. Preserve original annotations as immutable records; adjudication is a separate additional record and must never overwrite independent ratings. Record the rubric version and annotation instructions with every batch. Collect ratings from at least two qualified annotators per item and report panel composition, domain coverage, and missingness.

`analyze_ordinal_annotation_agreement(annotations)` computes a Krippendorff-style alpha using squared normalized rank differences on the declared 1–5 ordinal scale. It reports overall and per-domain agreement, observed and expected disagreement, category counts, and annotation/item/annotator counts. Ratings absent from the input are treated as missing; each included item must still have at least two ratings. All records in one call must use the same rubric version. Alpha is undefined when expected disagreement is zero (for example, a panel that assigns the same category to every item); the result is null rather than an artificial perfect score. Negative alpha values are retained. There are no universal acceptance thresholds: interpret agreement alongside domain expertise, panel size, category prevalence, and the annotation design.

This is a reliability diagnostic, not proof of label validity, scientific truth, or representativeness. The squared-rank distance is explicitly versioned as `imia_quadratic_ordinal_krippendorff_alpha_v1`; comparisons across different rubric versions or distance definitions are not interchangeable. Human priority ratings remain operational judgements and must not be presented as objective scientific ground truth.


## Annotation batch governance and pilot preregistration

The batch manifest contract is published at
`schemas/tic_annotation_batch.schema.json`. It captures protocol/rubric
versions, dataset role, domain coverage, item count, minimum annotator coverage,
a deterministic randomization seed, explicit blinding conditions, a SHA-256
digest for the frozen shared context, inclusion/exclusion criteria, missingness
policy, immutable raw ratings, separate adjudication, and privacy safeguards.
The manifest is process provenance, not evidence that a pilot was conducted
or that its ratings are valid.

The operational preregistration, handling, and release checklist is in
`docs/TIC_ANNOTATION_PILOT_PROTOCOL.md`. CI validates both the batch manifest
and per-rating annotation schemas, including negative tests for blinding,
privacy, provenance, and rubric-version drift. The pilot must remain distinct
from later calibration data; train/validation/test custody is defined before
any future weight fitting. No human annotations or pilot measurements are
included in this change.


## Reproducible annotation batch validator and report

Run the validator from the repository root after installing the optional
annotation dependencies:

```bash
pip install -e ".[annotation-test]"
python scripts/tic_annotation_report.py \
  --manifest path/to/batch-manifest.json \
  --annotations path/to/ratings.jsonl \
  --context-bundle path/to/frozen-context.txt \
  --output path/to/annotation-report.json
```

The context-bundle argument is optional; when supplied, its SHA-256 digest
must match the manifest. The tool validates both JSON Schemas and cross-file
invariants (declared domains, item count, minimum annotator coverage, and
rubric consistency), then records manifest/data/context digests and coverage
summaries. It computes the existing ordinal agreement metric only when every
item meets the manifest's minimum annotator count. Otherwise it emits an
explicit insufficient-coverage status and no alpha value; it never imputes
ratings.

The report contains no rationales or annotator identifiers. It includes
pseudonym-free per-annotator coverage distribution summaries, item coverage,
domain coverage, and provenance hashes. Reports are descriptive reliability
artifacts, not proof of representativeness, label validity, scientific truth,
or GSI calibration. Keep the source JSONL and manifest immutable and access
controlled; the report does not replace the raw records or custody log.
