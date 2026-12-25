# W25.7b — Operational Scientific-Memory Backup/Restore Drill

## Purpose
Verify that a retained ResearchOS SQLite database can be restored into a fresh
database while preserving its verified event history, record order, lineage,
and exact-field retrieval indexes.

## Procedure
1. Open the source database read-only.
2. Create a consistent backup using SQLite's online backup API. Do not copy only
   the main database file while ignoring WAL/SHM sidecars.
3. Record backup size and SHA-256 digest.
4. Restore the retained backup with SQLite's backup API into a new destination.
5. Run SQLite integrity_check and ResearchEventStore/ScientificMemory verification.
6. Rebuild retrieval indexes from restored immutable events.
7. Compare ordered record content, event count/head, record count, and indexes.
8. Emit a machine-readable report and fail closed on any mismatch.

## API
Call imia.scientific_memory_recovery.run_recovery_drill with source, retained
backup, fresh restore paths, and session_id. Both output paths must not exist.
Keep the retained backup outside the source failure domain and retain the report
independently.

## Acceptance criteria
- Backup and restore SQLite integrity checks return ok.
- Source and restored event histories both verify.
- Event count and head digest match exactly.
- Record order/content, record count, and all rebuilt indexes match.
- Path collisions, overwrite attempts, missing sessions, invalid chains, and
  comparison mismatches fail closed.
- A fresh operational environment runs the drill from retained artifacts.

## Validation boundary
Automated fixture tests validate implementation behavior, not the independent
operational restore exercise itself. A successful drill establishes recoverability
and internal storage integrity only; it does not authenticate sources, prove
claims, validate experiments, establish scientific truth, or constitute
independent scientific replication.
