# Dependency assurance

The bounded transactional discharge path checks the full ancestor closure in the same SQLite write transaction as discharge. Missing or non-discharged ancestors block discharge; cycles fail closed. The report lists ancestors and blockers and is JSON-serializable.

This is not a global proof acceptance policy: legacy review paths remain outside this registry. The report checks recorded states, not independent proof validity. Local database and Lean executable remain trusted. No Millennium Prize Problem solution is established. Concurrent lifecycle operations rely on SQLite write locking; dedicated concurrency tests and legacy-path migration remain future work.

Run the test suite with the repository's documented test command.
