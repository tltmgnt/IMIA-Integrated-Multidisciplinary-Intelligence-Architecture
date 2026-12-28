# Cross-language SAT witness verification

This check feeds identical DIMACS inputs and solver-output artifacts to the Rust
and C++ SAT witness checkers. The Rust implementation parses the conventional
solver status and assignment records, then checks the complete assignment using
the existing CNF semantics. The independent C++17 checker parses the same files
without calling Rust.

The shared fixtures cover a valid witness, a false witness, status-only UNSAT,
an incomplete assignment, and duplicate variable assignment. CI requires both
implementations to agree with the expected acceptance decision.

This is finite differential software evidence only. It is not a formal
Rust/C++ refinement theorem, a proof of solver correctness, an UNSAT proof
checker, or a P-vs-NP result. UNSAT requires a separately specified proof
certificate format and independent certificate verifier.
