# IMIA 1.8: Evidence-to-claim assessment

The assessment engine aggregates explicit reviews of registered evidence for a claim. It records evidence metadata digests, reviewer rationale and unresolved deficiencies. It does not authenticate reviewers or establish source truth.

## Example

```python
from imia.evidence_assessment import Assessment, assess
# records is a list of validated EvidenceRecord objects
reviews = [Assessment("c1", "e1", "reviewer", "supports", "Measured result")]
result = assess("c1", "author", records, reviews)
```

A contradiction yields contested; missing support, uncertain reviews or unreviewed evidence yields inconclusive. Otherwise the result is supported. Reviewer names must differ from the author; this is not proof of real-world independence. Digests cover record metadata, not source bytes. Evidence quality and identity must be established separately.

This is a review aggregation primitive, not automatic TECT-X promotion, scientific proof, or reproduction. Connect it to the ledger and controller in a subsequent milestone. Run `pytest` to validate.
