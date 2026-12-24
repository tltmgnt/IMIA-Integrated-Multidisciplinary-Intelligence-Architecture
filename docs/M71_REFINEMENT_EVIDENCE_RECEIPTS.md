# M71 — Content-addressed refinement evidence receipts

M71 adds a receipt builder for finite-resolution diagnostics. It accepts
caller-supplied execution snapshots and records a SHA-256 digest of each
canonical JSON input and output snapshot, paired with its resolution label
and observed metric value.

## Receipt contract

Every row binds:
- resolution label;
- finite metric value;
- canonical JSON input SHA-256;
- canonical JSON output SHA-256.

The receipt also records the problem, method, metric, and successive
absolute-difference / ratio diagnostics. Non-JSON snapshots, non-finite
metrics, duplicate labels, and misaligned series fail closed.

## What the receipt does not establish

- It does not execute or independently reproduce a campaign.
- It does not authenticate the producer of a snapshot.
- It does not prove that resolution levels form a consistent numerical scheme.
- It does not establish convergence or provide an error bound.
- It cannot promote a ResearchOS claim or certify a theorem.

For Navier–Stokes, users may attach outputs from multiple time-step or
Fourier-mode runs. Until scheme-specific stability, consistency, and
hypothesis checks are supplied, the record remains
FINITE_RESOLUTION_DIAGNOSTIC. For Riemann samples, a refinement receipt
does not extend the Re(s)>1 absolute-tail formula to the critical line.
