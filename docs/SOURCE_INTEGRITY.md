# IMIA 2.1: source integrity

Fingerprint caller-supplied bytes with SHA-256 and bind the fingerprint to
the evidence ID, source ID and existing evidence metadata digest. Retain the
fingerprint separately, then call `verify` with the same evidence record and
newly obtained bytes. Results are match, content_mismatch or metadata_mismatch.

```python
from imia.source_integrity import fingerprint, verify
# record is a validated EvidenceRecord; source_bytes is bytes.
baseline = fingerprint(record, source_bytes)
status = verify(record, source_bytes, baseline)
```

This is a local primitive, not a source retrieval service or a signature.
A match means the supplied bytes and metadata match the retained baseline;
it does not prove authenticity, correctness, provenance of acquisition, or
that the baseline was trustworthy. Protect the baseline independently.
The caller must define the exact byte representation and obtain the source.
No automatic TECT-X promotion or audit-bundle integration is performed.

Run `pytest tests/test_source_integrity.py` and the full suite before merge.
