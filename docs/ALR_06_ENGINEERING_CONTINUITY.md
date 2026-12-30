# ALR-06 engineering continuity

- **Branch:** feat/alr-06-independent-reproduction
- **Code head before this record:** 4ac700ca5243ec981dd346981dd7e00f942a5401
- **Objective:** assess two laboratory run manifests for independent repeatability over identical pinned inputs and source.
- **Implementation:** validates completed runs, source/input digests, command/toolchain/output digests, distinct run IDs/operators/environment digests; matching outputs yield REPRODUCED for the pinned pair, mismatches yield NOT_REPRODUCED.
- **Tests authored:** matching independent runs, same-operator rejection, same-environment rejection, output mismatch, wrong input digest.
- **Known limitations:** no experiment launch, identity authentication, environment attestation, artifact retrieval, CampaignEvidenceRegistry registration, or scientific truth assertion.
- **Verification:** focused ALR run 52647347237 was QUEUED at the code head. Generic CI run 52647343565 and curriculum intake run 52647345081 concluded FAILURE with no job records exposed. Cause UNKNOWN / UNCLASSIFIED. No test PASS is claimed.
- **Independent reproduction:** NOT PERFORMED.
- **Disposition:** IMPLEMENTED; VERIFICATION PENDING.
