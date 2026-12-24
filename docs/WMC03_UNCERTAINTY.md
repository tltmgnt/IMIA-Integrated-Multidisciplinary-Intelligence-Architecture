# WMC-03 uncertainty and randomization inference

## Scope

`imia.wmc03_uncertainty.evaluate_wmc03_uncertainty` independently recomputes
the Bernoulli-assignment Horvitz–Thompson finite-sample ATE from unit-level
observations and supplied assignment probabilities. It adds a design-based
variance estimate, an approximate 95% Wald interval, and Fisher sharp-null
randomization inference.

## Statistical contract

The estimator is

[
\widehat{\tau}_{HT}=\frac{1}{n}\sum_i
\left[\frac{Z_iY_i}{p_i}-\frac{(1-Z_i)Y_i}{1-p_i}\right].
]

Under independent Bernoulli assignment with known propensities (p_i), the
variance contains an unobserved cross-potential-outcome term. The inequality
(Y_i(1)-Y_i(0))^2 >= 0 yields a conservative variance upper bound; the
implemented expression below is an unbiased estimator of that upper bound:

[
\widehat{V}_{\mathrm{upper}}=
\frac{1}{n^2}\sum_i
\left[\frac{Z_iY_i^2}{p_i^2}
+\frac{(1-Z_i)Y_i^2}{(1-p_i)^2}\right].
]

The resulting standard error is based on an unbiased estimator of a conservative
variance upper bound under the stated design. The 95% interval uses a normal
critical value and is explicitly marked approximate; it is not an exact finite-
sample confidence interval and may be very wide or poorly calibrated in small
samples or with extreme probabilities.

The two-sided randomization p-value tests Fisher's sharp null that every unit's
treatment effect is zero. The evaluator enumerates all (2^n) independent
Bernoulli assignments when (n) is within the configured limit; otherwise it
uses seeded Monte Carlo draws and the +1 correction. This is not a test of the
weak null that the average treatment effect is zero.

## Fail-closed design boundary

The implementation accepts only independent Bernoulli assignment with known,
strictly interior unit-level probabilities. Blocked, clustered, paired, and
fixed-count randomization are not silently treated as Bernoulli designs. The
module does not address interference, noncompliance, attrition, missing
outcomes, or post-treatment selection.

The result includes `independent_reproduction_status=NOT_PERFORMED`: a second
routine inside the same repository is not external independent reproduction.
No scientific claim is asserted. See WMC-03 identification documentation for
the assumptions needed to interpret the estimate causally.
