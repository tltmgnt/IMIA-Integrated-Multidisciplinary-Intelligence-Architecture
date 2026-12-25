# Independent proof reproduction receipts

Do not create a receipt until an independent person or team has actually reconstructed the submitted mathematical argument.

For campaign `{problem-id}`, place the receipt at:

`research/paper1/reproductions/{problem-id}.json`

Required schema: `imia.paper1.independent-proof-reproduction.v1`.

Required fields:
- `campaign_id`, `problem_id`
- `reproducer_id`, `reproducer_affiliation`, `conflict_declaration`
- `independent_implementation_description`
- `source_argument_sha256` matching an argument digest in the campaign evidence register
- `reproduction_artifact_path` and its actual `reproduction_artifact_sha256`
- `comparison_method`
- `same_implementation_as_original: false`
- `same_operator_as_original: false`
- `reconstruction_scope`: `FULL_ARGUMENT`, `NAMED_LEMMAS_ONLY`, or `FORMAL_PROOF_RECHECK`
- `review_decision`: `PENDING`, `ACCEPTED`, `REJECTED`, or `NEEDS_REVISION`

The audit checks that the reproduction artifact exists within the repository and matches its digest, and that the source digest refers to a submitted argument. The audit does not authenticate identity, affiliation, conflicts, or actual organizational independence. Those require external review. A record is not proof of mathematical correctness and never promotes a theorem claim automatically.

Never populate this directory with same-runtime replay records or fabricated reviewer details.
