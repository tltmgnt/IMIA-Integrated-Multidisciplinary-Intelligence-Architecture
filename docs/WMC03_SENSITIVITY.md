# WMC-03 bounded omitted-confounder sensitivity

## Model

For an observational estimate adjusted for declared confounder strata, this
module considers one additional unmeasured binary confounder (U). Under an
additive outcome model, omitted-variable bias is bounded by

[
|B_U| \leq |\beta_U|\,|P(U=1\mid A=1)-P(U=1\mid A=0)|.
]

The user supplies an upper bound (M) on (|\beta_U|) and an upper bound
(Gamma) on the prevalence imbalance. The worst-case effect interval is

[
[\widehat{\tau}-M\Gamma,\;\widehat{\tau}+M\Gamma].
]

The output also reports a grid and the prevalence-imbalance tipping point
(\lvert\widehat{\tau}\rvert/M), when (M>0).

## Interpretation

This is a transparent partial-identification diagnostic under a narrow,
explicit one-binary-confounder additive model. It is not estimated from the
observed data, does not handle multiple omitted confounders or nonlinear
interactions, and does not prove exchangeability. The user-supplied bounds must
be justified externally. A sign-robust interval is conditional on those bounds
and all other identification assumptions. The module never asserts a scientific
claim or promotes the causal estimate.
