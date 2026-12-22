# G6 structured dependency export

Import IMIA.DependencyExport in a trusted Lean project and use
`#imia_deps Fully.Qualified.name` to emit an IMIA_DEPS JSON record.
The command examines the declaration type and available value for constants.
Use exact fully qualified names. The exporter is a prototype requiring a live
Lean build and integration test before use as evidence.

The Python adapter parses the JSON portion of each record and traverses the
supplied declarations from a root. It reports missing declarations, cycle
back-edges, duplicate records and unavailable values. An unavailable value
can be an axiom or another declaration without an accessible body; it is not
automatically an axiom. The cycle report is not a complete enumeration of cycles.

This is not a complete automatic environment traversal. The caller must collect
each declaration's export, bind records to the same trusted Lean environment
and candidate, and authenticate execution evidence. It does not establish
semantic correspondence, proof validity, or a Millennium Problem solution.
No claims are promoted. Synthetic Python tests cover graph handling; live
Lean export and end-to-end attestation remain outstanding.
