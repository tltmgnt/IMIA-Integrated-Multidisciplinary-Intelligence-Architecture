# Independent C++17 DRAT verifier

The `verify_drat.cpp` program is a second executable implementation of a bounded text-DRAT profile. It is separate from the Rust implementation in `rust/imia-cnf/src/drat.rs`.

## Build and run

```sh
c++ -std=c++17 -Wall -Wextra -Werror -pedantic cpp/imia-cnf/verify_drat.cpp -o imia-cnf-verify-drat
./imia-cnf-verify-drat formula.cnf proof.drat
```

A successful run prints `VERIFIED_UNSAT`. The checker supports DIMACS CNF, text DRAT additions checked by RUP or RAT (first literal is the pivot), clause deletion, and a derived empty clause as the terminal condition. Proof records are whitespace-delimited and may span physical lines.

## Independence and limitations

- Implemented separately in C++17; it does not call, link, or wrap the Rust checker.
- Differential evidence only; it is not formally verified and does not prove Rust/Lean refinement.
- Bounded profile, not full DRAT-trim compatibility. Binary/compressed and extended proof formats are not claimed.
- The CLI does not yet bind the source digest to an externally trusted expected value or emit a provenance manifest. Preserve and hash exact CNF/proof artifacts separately.
- A successful check supports only unsatisfiability of the exact finite CNF under this profile. It says nothing about P vs NP.

## Tests

Run `bash cpp/imia-cnf/tests/test_verify_drat.sh`. CI compiles with strict C++17 warnings and exercises RUP, RAT, deletion, multiline parsing, invalid proof rejection, truncation, and literal-range rejection.