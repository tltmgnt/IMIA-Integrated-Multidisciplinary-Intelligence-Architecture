# TIC finding replay contract v1

Schema: imia.tic-replay.v1.

The caller supplies retained dataset bytes, the exact execution configuration,
the backend name/version, and a runner for that backend. Replay fails closed unless
the finding passes structural validation, dataset bytes match dataset_sha256,
the canonical configuration digest matches provenance.configuration_sha256, and
the backend name/version match the recorded identity.

The runner receives (dataset_bytes, filtration, configuration). Its JSON-compatible
output is canonically hashed and compared with both the recorded output digest and
payload. Results distinguish REPLAY_BLOCKED, REPLAY_FAILED, DIVERGED and REPRODUCED.

This module does not retrieve or retain artifacts, install backend environments,
authenticate backend binaries, or guarantee deterministic hardware/runtime behavior.
The caller governs artifact storage and runner selection. A matching output establishes
computational replay under supplied inputs and declared backend identity only; it is
not independent scientific replication or proof of the underlying claim.
