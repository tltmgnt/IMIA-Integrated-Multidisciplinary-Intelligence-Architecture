# W27.44 — Pinned External Replay Harness

## Purpose

The harness checks whether the externally published proof artifacts and verification packages can be rebuilt or replayed at the exact source revisions recorded in the six IMIA reproduction-request packets. It creates a separate checkout for each campaign, executes documented commands in order, retains stdout/stderr, and records SHA-256 digests and exit codes.

This is deliberately a **replay harness**, not an independent mathematical reproduction system.

## Run it

In GitHub Actions, open **Pinned external proof-artifact replay** and choose **Run workflow**. Leave the campaigns input as all, or enter comma-separated IDs:

- P1-RH
- P1-NS
- P1-YM
- P1-HODGE
- P1-BSD
- P1-PNP

The workflow is manual because the RH and Yang–Mills replays are resource-intensive and external toolchains may change availability. It uses a read-only repository token and uploads logs/results as a 90-day artifact.

For a local run with Git, Python 3.11+, elan, and native Lean build prerequisites:

    python3 scripts/run_external_replay.py \
      --manifest research/external-replay/manifest.v1.json \
      --output-dir /tmp/imia-external-replay

Select one campaign by adding --campaign P1-RH; repeat the flag to select multiple campaigns. The default per-command timeout is six hours. Each selected campaign is checked out into a new directory at the full 40-character commit recorded in the manifest. The runner aborts that campaign if the checked-out SHA differs from the pin or a command fails.

## Evidence retained

The output directory contains:

- manifest.json: exact manifest used, with its digest recorded in results.json;
- one campaign result JSON per campaign;
- results.json: aggregate status and explicit scope boundary;
- one isolated source checkout per campaign;
- command stdout/stderr logs and their SHA-256 digests.

Each command record includes its argument vector, working directory, start/end time, duration, timeout, exit code, status, and log digests. A failure or missing executable is recorded as failed/unavailable; later commands in that campaign are not run after the first failure. Other campaigns continue.

## Scope and interpretation

A passed campaign means only that all commands in that manifest entry exited successfully at the pinned source commit in the recorded runner environment. It does not establish:

- that the upstream repository or its authors are authentic or trustworthy;
- that the formalized theorem exactly matches a Clay target;
- that the mathematics is correct beyond what the invoked tools check;
- that an adversarial build was sandboxed;
- that an independent mathematician reconstructed the proof;
- that the work is independently reproduced, expert accepted, or a Millennium problem solved.

The six entries preserve these target boundaries:

| Campaign | Replay boundary |
|---|---|
| RH | Pinned compact Lean project build and axiom-print command |
| Navier–Stokes | Pinned Lean build and Comparator commands for the registered challenge files |
| Yang–Mills | Upstream integrity check and documented full package runner |
| Hodge | CM abelian-variety Comparator special case only |
| BSD | Weak rank-equality Comparator challenge only |
| P versus NP | Arithmetic VP/VNP formalization only, not Boolean P versus NP |

Hodge, BSD, and P versus NP use separate clean checkouts of the same pinned openai/math commit. Their commands are executed independently to prevent generated build state from being shared.

The Yang–Mills upstream instructions explicitly describe the portable runner's limitations: its fake-landrun launcher is not Linux/Landrun isolation. The artifact records the actual environment; it must not be represented as a sandbox-security result.

## Governance

The runner writes the result boundary REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION, sets targets_solved to an empty list, and records zero accepted independent reproductions and expert reviews. It never edits the source reproduction-request packets or creates receipts. A separate named reviewer, independent derivation, conflict declaration, clean-room evidence, and human assessment remain required before any reproduction or acceptance state can change.

Manifest changes require a reviewed PR. Update pins only from the corresponding source-of-truth reproduction packet after review; never silently follow a default branch.
