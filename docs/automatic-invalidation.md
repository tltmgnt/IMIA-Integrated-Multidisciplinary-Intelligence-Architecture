# Automatic invalidation
Lean execution recording now invalidates discharged obligations bound to earlier execution evidence for the same certificate in the same SQLite transaction. Registered dependent obligations are traversed and reopened as well. Dependencies are registered with add_dependency; cycles and unknown nodes are rejected. Discharge requires all registered parents to be discharged.

This applies to the opt-in transactional registry and the execute() writer only. Direct database writes, older review registries and external execution paths remain outside the gate. No background watcher or authenticated reviewer identity is provided. Database and local Lean are trusted. Reopening events use the existing lifecycle history. Repeated identical evidence does not invalidate a discharge. Dependencies must be registered explicitly; they are not inferred from mathematics.

Tests use mocked Lean. Concurrency and full end-to-end CI verification remain necessary. Scope is bounded coefficient-list equality, not a Millennium Prize Problem solution.
