# Transactional universal generalization

The scoped generalization adapter uses the existing formal obligation and
dependency registry. Generate an artifact, execute it using the local Lean
runner, and call transition with a reviewer and the latest evidence hash.
Calling without a reviewer reconciles state. Dependency blockers prevent discharge.

A new execution conservatively reopens discharged generalization obligations
and their descendants in the same database transaction. The runner must call
the invalidation hook. Re-review is required even if a new run succeeds.

The scope is integer Horner evaluation of the exact certificate lists, not
arbitrary polynomial identities or a Millennium Problem. The local executable,
reviewer identity and database are trusted. Hashes are not signatures.
Tests mock Lean; run the pinned Lean toolchain separately for formal checking.
