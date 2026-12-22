# Multi-Problem Theorem-Discovery Performance Benchmark

## Purpose
Milestone 180 defines a common, deterministic reporting format for the six open Millennium Problems using the canonical problem adapters. It supports portfolio-level visibility into research workflow activity, evidence coverage, reproducibility, review, formal execution, and resource use.

## Scope
The canonical open set is Riemann Hypothesis, P versus NP, Navier–Stokes existence and smoothness, Yang–Mills existence and mass gap, Hodge Conjecture, and Birch and Swinnerton-Dyer. The solved Poincaré Conjecture is excluded from active benchmark portfolios and remains available only as a historical positive control elsewhere in IMIA.

## Per-problem input contract
Each caller-supplied benchmark input binds campaign ID, problem ID, statement ID/version/digest, source digest, and an evidence-manifest digest. It records:
- status for every canonical research track;
- candidate count and proof-obligation coverage;
- supporting, contradictory, and inconclusive evidence counts;
- reproduced and independently reviewed candidate counts;
- Lean accepted, rejected, and inconclusive counts;
- resource units, elapsed seconds, and explicit blockers.

The evaluator validates count bounds, canonical track coverage, finite resource measurements, SHA-256 syntax, and consistency between completed tracks and track states.

## Metrics
Per-problem metrics are normalized rates in [0,1], with zero returned when the denominator is zero:
- research-track coverage = completed canonical tracks / canonical tracks;
- proof-obligation coverage = covered obligations / registered obligations;
- evidence support, contradiction, and inconclusive rates = corresponding classified evidence / all evidence;
- reproducibility, independent-review, and Lean outcome rates = corresponding candidate counts / candidates;
- candidates per resource unit = candidate count / resource units.

Portfolio obligation coverage is weighted by total obligations; reproducibility, independent review, and Lean acceptance are weighted by total candidates. Raw counts and per-problem metrics remain available so aggregation cannot hide the underlying scale.

## Decisions
A portfolio receives COMPLETE_SIX_PROBLEM_BENCHMARK only when it contains exactly one validated input for each of the six canonical open problems. Otherwise it is INCOMPLETE_SIX_PROBLEM_BENCHMARK and explicitly lists missing problems. Duplicate problem entries and solved-problem entries are rejected.

## Interpretation and limitations
- The benchmark aggregates caller-supplied measurements. It does not launch agents, create candidates, inspect evidence bytes, validate the correctness of proof obligations, rerun experiments, or execute Lean.
- A reported Lean acceptance rate measures the status count supplied by the caller; it is not a proof-validity rate.
- Research tracks and obligations differ mathematically between problems. Normalized process metrics aid workflow comparison but do not make the underlying mathematical tasks equivalent or establish comparable difficulty.
- Candidate throughput is not theorem-solving progress unless supported by independently assessed mathematical value.
- Evidence counts and manifest digests do not establish evidence truth or provenance by themselves.
- Poincaré is excluded from the active six-problem denominator.
- Every report preserves proof_validity=NOT_VERIFIED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests
Synthetic tests cover the complete six-problem set, incomplete portfolios, Poincaré exclusion, duplicate problems, invalid count bounds, canonical track requirements, invalid resource measurements, digest tampering, and proof-state safeguards.
