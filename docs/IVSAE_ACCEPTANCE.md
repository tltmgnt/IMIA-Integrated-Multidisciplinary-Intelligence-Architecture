# IVSAE integration acceptance (prototype)
Run from an installed checkout:

```bash
pip install -e '.[dev]'
python -m unittest discover -s tests -p 'test_integration_acceptance.py' -v
python -c 'import json; from imia.integration_acceptance import run_acceptance; print(json.dumps(run_acceptance(), indent=2))'
```

The report checks a bounded integer workflow with a known optimum, audit consistency, a modified artifact, an infeasible problem and an exceeded execution budget. The report's passed field is true only if all five checks pass. The workflow's own verifier shares arithmetic helpers with the generator; it is not an independent implementation. Audit hashes are not signatures and can be recomputed by an editor.

## Acceptance boundary
This is a narrow integration smoke test, not acceptance of the full IMIA architecture. It does not exercise six research campaigns, TKI temporal dependencies, ISVEE independent reproduction, TECT governance, or scientific validity. No external execution, identity verification, or independent replication is performed. Run the tests and inspect CI on the proposed commit before merging. Further work should connect the actual campaign orchestrator and add independently produced evidence and dependency invalidation tests.
