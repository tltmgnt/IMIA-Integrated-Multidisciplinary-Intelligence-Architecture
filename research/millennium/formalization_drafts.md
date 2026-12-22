# Formalization drafts

The extraction-to-obligation pipeline generates six empty draft specifications.
Each retains its problem ID, source PDF digest and transcription obligation ID.
The output records the registry digest and missing fields. Objects, definitions,
hypotheses, quantifiers, conclusion, lemmas and verification targets must be
filled by mathematical review against the official source. No theorem is inferred
from PDF text. A draft is not a proof, a formal language encoding, or a verified
statement. Field completeness alone does not establish correctness.

Run after building the obligation registry:
`python scripts/build_millennium_formalization.py`
