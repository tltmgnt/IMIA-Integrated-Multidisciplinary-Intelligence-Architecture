# W26.9 — Paired held-out evaluation uncertainty summaries

## Purpose

W26.8 reports per-case active-learning minus baseline realized-information-gain deltas. W26.9 adds a deterministic, dependency-free summary of those paired deltas: a percentile bootstrap interval for the mean and an exact two-sided sign test.

## Contract

Call `summarize_paired_deltas(deltas, confidence_level=0.95, resamples=10000, seed=20261225)` with the ordered per-case paired differences in bits. Positive values favor active learning; negative values favor the named baseline. Ties are retained in counts and excluded from the sign-test denominator.

The bootstrap resamples whole paired case deltas with replacement. The exact sign test uses the binomial distribution conditional on the non-tied pairs. Seed, resample count, confidence level and interval endpoints are returned.

## Interpretation limits

- The percentile interval is conditional on the supplied cases and an independent, exchangeable case-sampling interpretation. The code cannot verify independence, representativeness, preregistration, or absence of selection leakage.
- The sign test tests directional balance among non-tied supplied pairs under its null; it is not an effect-size estimate.
- No multiplicity correction is applied across multiple baselines.
- Small samples can yield coarse intervals and low power. Report case count and all per-case deltas alongside summaries.
- These statistics do not authenticate outcomes, establish that experiments were executed, prove active learning is superior, or establish scientific truth.

## Acceptance gate

Unit tests must cover deterministic replay, ties, all-tie behavior, invalid numeric/configuration inputs and exact small-sample sign-test values. Any empirical superiority claim additionally requires a predeclared, independently curated held-out dataset, justified sampling unit, baseline protocol, multiplicity plan and uncertainty analysis.
