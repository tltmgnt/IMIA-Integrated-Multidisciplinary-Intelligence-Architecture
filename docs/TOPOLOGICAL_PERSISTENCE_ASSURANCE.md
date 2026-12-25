# Topological Persistence Assurance

## Scope

`imia.topological_assurance.assess_vietoris_rips_persistence` compares IMIA's
finite Vietoris-Rips filtration and boundary-matrix persistence calculation
with GUDHI's independently implemented Rips complex and simplex-tree
persistence routines.

The current adapter is intentionally restricted to finite Euclidean point
clouds, a finite maximum edge length, a declared simplex-dimension truncation,
and homology over GF(2). Resource limits are explicit and inherited from the
IMIA filtration constructor. Exceeding a resource limit raises an error; no
partial filtration is certified.

## Comparison protocol

1. Construct the filtration using IMIA's deterministic clique enumeration.
2. Construct the same bounded Rips complex with GUDHI.
3. Compare the complete simplex sets and filtration values using the declared
   absolute tolerance.
4. Compare positive persistence intervals over GF(2), omitting zero-length
   bars whose pairing may depend on tie ordering.
5. Exclude the highest realized homological dimension from persistence
   comparison because a dimension-truncated complex has no higher-dimensional
   cofaces available to kill those classes.
6. Record both implementations, GUDHI version, parameters, counts, interval
   outputs and SHA-256 fingerprints in a claim dossier.

## Fail-closed interpretation

Any mismatch blocks the claim. Agreement produces an independent computational
check, but the mathematical assurance gate remains blocked until the required
software validation, reproducibility evidence and mathematical review are
separately supplied.

The result does not validate the point-cloud sampling design, measurement
calibration, noise model, scientific representativeness or interpretation. It
does not establish a theorem about an unobserved or infinite point cloud, nor
does it mutate TECT state or assert scientific truth.

## Reproduction

```bash
pip install -e ".[dev,topology-test,annotation-test]"
ruff check src/imia/topological_assurance.py tests/test_topological_assurance.py
pytest -q tests/test_topological_assurance.py tests/test_tic_gudhi.py
```

These tests provide finite differential evidence for the exercised inputs and
software versions. They are not a proof of the implementation for every input.
