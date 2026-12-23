# TIC blinded annotation pilot: preregistration and handling protocol

## Purpose and limits

This protocol turns the ordinal gap-urgency rubric into a reproducible, auditable
pilot. The pilot asks whether qualified annotators can apply the declared
urgency rubric consistently across more than one scientific domain. It does
not test whether a gap is scientifically real, whether the target model is
correct, or whether the Gap Severity Index is calibrated.

Do not create or publish synthetic human ratings as if they were collected.
Keep pilot data separate from any future train, validation, or test corpus.

## Before annotation begins

1. Freeze the item set, domain labels, evidence packet, and target-context
   description. Compute SHA-256 over a canonical UTF-8 representation of the
   shared context bundle and record it in the batch manifest.
2. Complete
   `schemas/tic_annotation_batch.schema.json`. Use a unique batch ID, UTC
   timestamp, declared dataset role, domains, item count, randomization seed,
   inclusion/exclusion criteria, and privacy commitments.
3. Use rubric version `gap-urgency-v1` and protocol version
   `tic-annotation-pilot-v1`. Any rubric wording change requires a new rubric
   version and a new manifest; never silently pool versions.
4. Recruit at least two qualified annotators per item. Record qualifications
   and conflicts in a controlled study record, not in the public annotation
   JSONL. The public manifest should contain no names, email addresses, or
   direct identifiers.
5. Generate a deterministic randomized item order per annotator from the
   declared seed. Keep the assignment key and identity mapping in access-
   controlled storage separate from the exported annotation file.
6. Blind annotators to GSI values, model rankings, other annotators' ratings,
   and any proposed answer. Give every annotator the same frozen evidence
   packet for each item.

## Rating and missingness

Each JSONL record follows `schemas/tic_gap_annotation.schema.json`: one
annotator's rating of one item, with a rationale and optional evidence
references. Ratings are urgency to investigate or resolve the gap, not
confidence that a relationship is true.

- 1 negligible: no material downstream effect.
- 2 low: localized and readily reversible.
- 3 moderate: affects interpretation or a limited downstream component.
- 4 high: materially threatens a conclusion or critical dependency.
- 5 critical: blocks core validity, safety, or a consequential decision.

An absent record means missing, not zero and not an inferred rating. Never
impute missing ratings. Record reasons for non-response in a separate study
log without changing the raw annotation file. Every item included in the
agreement calculation must have at least two distinct annotators.

## Immutable data and adjudication

Store the original JSONL as an immutable, versioned artifact. Record its
SHA-256 digest and the manifest digest in the analysis report. Corrections
must be append-only amendments or a new version with an explicit change log;
do not overwrite raw ratings. If adjudication is needed, preserve it as a
separate artifact with adjudicator, rationale, and references to the original
annotation record IDs. Never substitute adjudicated values into the
independent-rating dataset.

Use pseudonymous annotator IDs. Keep the identity key outside the repository
and outside the exported dataset. Exclude direct identifiers and sensitive
personal information from rationales. Apply the institution's consent,
retention, access-control, and ethics-review requirements before collecting
human-subject data.

## Analysis and reporting

Compute the existing quadratic ordinal Krippendorff-style alpha using the
declared distance `((rating_a - rating_b) / 4)^2`. Report overall and
domain-stratified alpha, observed/expected disagreement, category counts,
item and annotator counts, missingness, and panel coverage. Preserve undefined
alpha when expected disagreement is zero and preserve negative values.

Report the exact rubric/protocol versions, manifest and data digests, item
sampling method, annotator qualifications/coverage, and any exclusions. Do not
use universal pass/fail thresholds. Low agreement triggers review of ambiguous
anchors and a separately versioned follow-up pilot; it does not justify
post-hoc relabeling. Agreement is reproducibility, not construct validity,
scientific truth, or representativeness.

## Dataset split firewall

The pilot is for rubric and workflow refinement only. Do not reuse pilot items
or ratings in a later held-out evaluation unless that reuse is explicitly
declared and the evaluation design is changed before any model evaluation.
For a future calibration corpus, freeze disjoint item IDs across train,
validation, and test; use training only for fitting, validation only for
selection, and the locked test set once for final evaluation. Keep the split
manifest and custody log with the dataset release. The split validator
(`scripts/tic_dataset_split.py`) checks exact item coverage, item metadata
consistency, declared source-batch roles, and that each declared leakage group
is confined to one split. The source-batch role mapping must be reconciled against the original batch
manifests and annotation exports using the signed source register. Generate an
Ed25519 key pair outside the repository; provision the public key through a
trusted channel and protect the private key in controlled custody. Build a
register containing each batch ID, dataset role, SHA-256 of the exact original
batch-manifest bytes, and SHA-256 of the exact annotation JSONL bytes. Sign it
with `scripts/tic_source_batch_sign.py`, then run the split validator with
`--source-register`, `--trusted-public-key`, `--batch-manifests-dir`, and
`--batch-annotations-dir`. Never commit private keys. The validator cannot
discover semantic or near-duplicate relationships omitted from
`leakage_group_id`; signature verification authenticates the register only
relative to the externally trusted public key.

## Held-out test access and one-time evaluation

After train/validation selection, freeze the candidate artifact and test-only
inventory. Use `docs/TIC_TEST_EVALUATION_PROTOCOL.md` and
`scripts/tic_test_evaluation.py` to record a signed access-authorization
event before the final test evaluation and a single signed completion event
afterward. The ledger binds the frozen split, exact test inventory, candidate,
protocol, preregistered metric IDs, evaluator, and report digest. Verify it
with an externally trusted Ed25519 public key. Keep private keys outside the
repository.

The ledger is an audit control, not an access-control service. Preventing
copying, unrecorded reads, or a second evaluation in a separately created
ledger requires restricted storage/service permissions, role separation,
immutable access logs, and a central append-only registry that enforces one
ledger per split. The current validator cannot establish that no unrecorded
access occurred.

## Release checklist

- [ ] Batch manifest validates against the published schema.
- [ ] At least two qualified independent annotators per included item.
- [ ] Blinding and randomized order documented.
- [ ] Frozen shared context hash recorded.
- [ ] Raw JSONL and manifest digests recorded.
- [ ] Missingness and exclusions reported.
- [ ] Raw ratings immutable; adjudication separate.
- [ ] Domain coverage and panel qualifications summarized without exposing identities.
- [ ] Reliability reported with all undefined/negative cases retained.
- [ ] No pilot result represented as scientific truth or GSI calibration.
