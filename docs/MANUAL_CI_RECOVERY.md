# Manual CI recovery

The CI and IMIA-ALR focused-test workflows expose `workflow_dispatch` so a
maintainer can request a fresh run when a completed run has no retrievable job
records or cannot be retried through the GitHub API.

This is a recovery mechanism, not a diagnosis or repair of an earlier run.
Manual runs execute the same jobs and commands as their normal triggers; they
do not change the test scope or downgrade required checks.

## Recovery procedure

1. Open **Actions** in the repository.
2. Select **CI** or **IMIA-ALR focused tests**.
3. Select **Run workflow**, choose the intended branch (normally `main`),
   and dispatch the workflow.
4. Record the run URL, run attempt, head SHA, job names, conclusions, and
   available logs.
5. Compare the run's exact head SHA with the commit under investigation.

A fresh successful run does not retroactively change the conclusion of an
earlier failed run. Preserve both records and classify the earlier run as
unresolved when its job-level cause cannot be recovered.
