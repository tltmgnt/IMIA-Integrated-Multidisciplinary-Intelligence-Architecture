# IMIA C++ CNF witness verifier

This is an independently implemented C++17 checker for finite SAT witnesses. It is
deliberately separate from the Rust imia-cnf implementation.

## Build and run

\`\`\`sh
c++ -std=c++17 -Wall -Wextra -Werror -pedantic \
  cpp/imia-cnf/verify_sat.cpp -o imia-cnf-verify
./imia-cnf-verify formula.cnf assignment.txt
\`\`\`

The formula uses DIMACS CNF. The assignment file uses the common solver-output
shape:

\`\`\`text
s SATISFIABLE
v 1 -2 3 0
\`\`\`

Every declared variable must have exactly one assigned value. The checker rejects
malformed headers, incorrect clause counts, missing clause terminators, literals
outside the declared variable range, contradictory or duplicate assignments, and
assignments that do not satisfy every clause.

## Explicit proof boundary

- A successful result verifies one satisfying assignment for one exact finite CNF.
- An UNSAT status line is rejected: it is not an independently checkable
  unsatisfiability proof certificate.
- This program does not run a SAT solver, verify UNSAT proof formats, establish
  asymptotic bounds, or prove/disprove P vs NP.
- C++ and Rust agreement is useful differential evidence, not a formal
  refinement theorem. Lean proof obligations remain separate.

## Tests

Run bash cpp/imia-cnf/tests/test_verify_sat.sh. The script compiles with strict
warnings and exercises a valid witness plus adversarial invalid cases.
