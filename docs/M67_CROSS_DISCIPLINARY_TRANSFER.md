# M67 — Cross-Disciplinary Discovery Transfer Ω

## Purpose
M67 tests whether a structural pattern described in one research domain can motivate a distinct, falsifiable candidate hypothesis in another domain. It separates pattern resemblance from receiving-domain validation.

## Workflow
1. Register a source finding with its domain, pattern, feature vector, mechanism description, boundary conditions, evidence-status label, and provenance references.
2. Supply an explicit source-to-target feature mapping and receiving-domain feature vector.
3. Calculate descriptive cosine similarity, mapping coverage, and an incompatibility penalty. Store a candidate transfer with its target-domain predictions and conditions.
4. Collect target-domain observations independently and compare them with the registered predictions.
5. Classify the transfer as inconclusive, supported in tested conditions, or contradicted in tested conditions. Preserve all events.

## Scoring
Compatibility score = cosine similarity × mapping coverage × (1 − min(1, 0.25 × incompatibility count)). This is a transparent triage heuristic, not a probability of truth. Caller-supplied mappings and feature scales can dominate the result; feature scaling and semantic validity are not inferred.

## Receiving-domain validation
Validation requires observations tied to declared target conditions and provenance references. Predictions must match the registered candidate predictions. Mean and maximum absolute errors are reported against an explicit tolerance. A contradiction is retained as a useful negative result. The minimum observation count is configurable.

## Assurance boundaries
Source-domain evidence status is not inherited by the receiving domain. M67 does not infer mechanisms, prove analogy, authenticate provenance, verify measurements, establish causality, or promote claims. “Supported in tested conditions” is a bounded empirical label, not universal generalization. New assessments should use a new candidate version/ID.

## Persistence and tests
SQLite records source findings, transfer proposals, assessments, and ordered events. Tests cover candidate generation, receiving-domain support, counterexamples, insufficient evidence, mapping errors, history, and missing sources. Test execution and CI remain independent acceptance gates.
