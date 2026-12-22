# Replayable finite checks

The `replayable_checks` module executes a versioned predicate from an explicit
registry using a manifest of candidate ID, finite integer values, and limit.
It produces a content-addressed evidence record. Replay verifies the record,
reruns the check and compares the resulting content digest.

The only registered predicate is a toy integer-square example. A candidate ID
does not establish semantic alignment with a predicate. Review the statement
and predicate independently. Replay assumes the same implementation of the
versioned predicate; version names are not code hashes. A matching replay
does not prove a theorem, authenticate an author, or validate the candidate's
mathematical meaning. The registry is not connected to the Millennium
pipeline or CI artifacts yet.
