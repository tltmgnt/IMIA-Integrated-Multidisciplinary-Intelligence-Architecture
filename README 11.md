# TKI-Ω Phase 3 — TECT review gate

Standalone Python 3.10+ SQLite prototype. Run `python -m unittest discover -v`.
Includes the Phase 2 temporal store and a separate version-scoped review ledger.

## Workflow
PROPOSED → UNDER_REVIEW → SUPPORTED → REPRODUCED. Review may also reject or mark inconclusive; reviewed states can be reopened according to `ALLOWED`. Each transition records reviewer, rationale, evidence references and UTC time. New versions begin independently. SUPPORTED and REPRODUCED require nonempty evidence references. Transactions serialize transition checks and writes.

Example:
```python
from gate import Gate
g = Gate('research.db')
g.transition('C1','v1','PROPOSED','researcher','Initial hypothesis')
g.transition('C1','v1','UNDER_REVIEW','reviewer','Begin review')
g.transition('C1','v1','SUPPORTED','reviewer','Reviewed evidence',['experiment-1'])
print(g.history('C1','v1'))
g.close()
```

## Limitations
Review identities and evidence are caller-supplied; no authentication, evidence validation, independence check, automatic reproduction, tamper resistance, or scientific truth guarantee. REPRODUCED is a recorded reviewer assertion, not an executed experiment. The gate and temporal store are separate; no automatic invalidation or synchronization. Phase 2 replay replaces entire claim versions and uses caller-supplied recorded times. No IMIA repository integration or CI verification has been performed.

## Next milestone
Connect claim versions to review decisions, propagate dependency changes to a revalidation queue, and require independent reproduction evidence before promotion. Test with synthetic fixtures before integrating real campaigns.
