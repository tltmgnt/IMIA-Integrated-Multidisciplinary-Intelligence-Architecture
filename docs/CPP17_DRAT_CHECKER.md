# Bounded C++17 text-DRAT checker

cpp/drat17_checker.cpp is a separately implemented C++17 checker for a deliberately bounded text-DRAT profile. It does not call or share code with the Rust parser, data structures, or checker implementation.

## Profile

- DIMACS input uses a p cnf header and zero-terminated clauses.
- Text-DRAT records are whitespace-tokenized; records may span physical lines.
- A proof comment is a line whose first non-whitespace character is c.
- The first literal of each nonempty addition is the RAT pivot.
- RUP is checked by unit propagation under the negation of the candidate clause.
- RAT checks every non-tautological resolvent against clauses containing the negated pivot.
- Deletions remove one matching clause; deleting an absent clause is ignored and counted.
- Acceptance requires a derived empty clause; syntactically valid records after the first empty clause are ignored, matching DRAT-trim semantics.
- Tautological and duplicate literals are rejected in this bounded profile.

This is not a claim of full DRAT-trim compatibility. Extended proof formats, binary DRAT, solver-specific extensions, and undocumented parser conventions are outside scope.

## Resource bounds

The implementation caps each DIMACS/proof input at 64 MiB, variables at 100,000, clauses at 1,000,000, total source literals at 10,000,000, proof records at 2,000,000, and an individual proof clause at 10,000,000 literals. These are defensive ceilings, not performance guarantees. RAT checking can be expensive; callers should additionally enforce process-level CPU and memory limits for untrusted inputs.

## Build and run

~~~sh
c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror cpp/drat17_checker.cpp -o drat17-checker
./drat17-checker --self-test
./drat17-checker formula.cnf proof.drat
~~~

GitHub Actions also runs the C++ self-test, a differential corpus against the Rust verify-drat command, Rust regression tests, and a sanitizer build.

## Assurance boundary

This is a bounded differential checker. Agreement with Rust reduces some implementation-specific common-mode risk but is not a correctness proof: both implementations may share conceptual errors, and both trust their runtime/compiler environments. This checker does not provide a Rust/Lean refinement proof, formal verification, full DRAT-trim compatibility, or an independent mathematical proof that the source formula is unsatisfiable.

The differential harness checks a small shared corpus; it is not independent reproduction. Follow-up gates include exact source/proof digest binding in the C++ report, pinned comparison against an established reference checker such as DRAT-trim, broader generated/adversarial corpora, independent reproduction, and adversarial review. No P versus NP claim follows from this work.


## Pinned reference evidence hardening

The E17 reference comparison is built from the pinned upstream DRAT-trim commit. The follow-up evidence manifest now binds the Rust, C++17, and reference binaries; records the exact checker argv, exit code, normalized verdict, duration, source/proof digests, and reference checkout identity; and is retained as a workflow artifact even when the corpus detects a disagreement.

See [DRAT reference evidence](DRAT_REFERENCE_EVIDENCE.md) for the manifest contract, corpus boundaries, and reproduction commands.