# IMIA 1.9: Governed evidence integration

`record_assessment` recomputes the 1.8 assessment for a claim and records
an explicit review decision in a TECT-X controller. The claim must already
be under review. Support requires a supported assessment and a reviewer
whose supplied name differs from the author. Inconclusive and rejected
decisions remain explicit human decisions, not inferred truth.

The bridge does not authenticate identity, establish the actual claim author,
verify source bytes, or persist assessment details in the controller event.
Retain the returned AssessmentResult alongside the controller history.
It does not grant reproduction or prove scientific truth. The caller must
provide the correct author and registered evidence and ensure reviewer
independence. Use the existing reproduction workflow separately.

Run `pytest tests/test_governed_evidence.py` and the full suite before merge.
