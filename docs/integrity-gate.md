# Integrated integrity gate

The gate combines the existing reachable prover-evidence graph with a
theorem-specific Lean axiom audit for each assessed obligation. A missing run,
name, bundle, or rejected audit prevents review readiness. Empty graphs fail
closed. The caller supplies the allowed axiom set and theorem-name mapping.

The gate does not establish proof validity. The caller must independently
authenticate the actual Lean execution, bind its result to the recorded
artifacts, and establish that the audited declaration corresponds to the
reviewed theorem. An axiom report alone is not a proof or authenticated
execution evidence. The existing graph policies remain in force.

Run the unit tests with the project's normal test command. The new tests
exercise gate composition using mocks; they do not execute Lean or establish
end-to-end proof correctness.
