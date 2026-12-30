# GitHub novelty evidence binding

Run from a checkout with a read-capable GitHub token:

    GITHUB_TOKEN=... python scripts/collect_novelty_github_evidence.py --repo tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture

The collector reads PR numbers cited in each novelty cluster's Evidence line, retrieves each PR's current head SHA and merge commit SHA, and queries GitHub check-runs separately for those exact SHAs. It records check names, completion state, conclusion, and details URL. The token is read from GITHUB_TOKEN or GH_TOKEN and is never written to output.

SUCCESS means every returned check-run conclusion is success, neutral, or skipped and all are completed. PENDING, FAILURE, NO_CHECK_RUNS_REPORTED, and UNAVAILABLE remain distinct. This is a snapshot; rerun it to refresh mutable PR/check state.

The collector does not infer that a check tested a specific file unless the workflow establishes that relationship. It does not conflate a PR head with its merge commit, infer scientific correctness from CI, or assess prior-art novelty or patentability. PR references are only as complete as the register's citations.
