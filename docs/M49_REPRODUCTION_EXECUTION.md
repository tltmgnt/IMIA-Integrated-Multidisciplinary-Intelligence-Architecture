# M49 — Persistent six-campaign reproduction execution

Run from an installed checkout:

```sh
python -m imia.reproduction_execution --output-dir ./research-runs
```

Each invocation creates a unique directory containing primary.json, comparison.json, six campaign dossiers and manifest.json. Existing artifacts are not overwritten. A failed run can leave partial artifacts; a completed manifest is written last. A mismatch returns a nonzero exit code.

The comparison uses the M48 alternative computational paths and checks selected observables with explicit tolerances. It does not establish full-output equality, independent operation, formal proof, or resolution of any Millennium Prize Problem. Digests provide integrity checks, not authentication. Outputs are local; this module does not submit claims to the evidence registry or send them externally.

Tests: `python -m pytest tests/test_reproduction_execution.py`. Tests are authored in this change; execution must be confirmed by CI or a local run.

## Follow-up

Integrate a distinct selected-observable evidence type with the registry, resolve the M47 primary identity metadata mismatch, and require separately authenticated operator and environment evidence before asserting independent reproduction. Do not promote bounded probe results to theorem verification.
