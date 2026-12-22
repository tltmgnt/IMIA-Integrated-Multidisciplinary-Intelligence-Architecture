# Exact identity certificates

The certificate kernel checks equality of integer polynomial coefficients in Z[x].
Inputs are coefficient sequences in ascending degree order, as in bounded discovery.

```python
from imia.discovery_workflow import run
from imia.identity_certificate import from_discovery
report = run([1, 2, 1])
result = from_discovery(report, report["payload"]["exact_matches"][0])
assert result["verification"]["status"] == "VERIFIED_IDENTITY"
assert result["review_state"] == "PENDING"
```

The checker reconstructs the certificate and checks each coefficient. A mismatch
returns a coefficient witness; malformed or altered certificates are invalid.
The discovery bridge replays the report before constructing the certificate.
A digest identifies content, not authorship or mathematical truth.

This is a narrow executable certificate checker, not a proof-assistant kernel
or a general theorem prover. It does not certify Millennium Prize Problems.
Review remains pending; no independent review is implied. Resource limits and
independent formalization of the checker are future work.
