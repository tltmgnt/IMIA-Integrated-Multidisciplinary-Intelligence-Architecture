# DRAT verification: formal boundary and independent reproduction protocol

## Purpose

The Rust `imia-cnf verify-drat` command checks a finite DRAT trace against one
specific DIMACS input. Acceptance means only that this implementation accepted
the supplied trace under its implemented DRAT rules and that the report records
the exact input and proof byte digests. It is not a solver-correctness theorem,
a proof that an arbitrary solver's status line is true, or a result about P vs NP.

## Trust boundary

The current executable checker is the trusted computing base for a successful
CLI result. SHA-256 source binding protects against accidental or deliberate
substitution only when the expected digest is obtained from a trusted,
independently recorded source. A digest does not establish that the source is
the intended mathematical instance.

The Lean layer must not import the Rust result as an axiom. It must define its
own CNF semantics and certificate semantics, or consume a narrowly specified
certificate format whose soundness theorem is proved in Lean.

## Formalization contract

The intended Lean development is staged:

1. Define finite literals, clauses, CNF databases, assignments, and satisfaction.
2. Define unit propagation as a relation or executable function and prove its
   soundness: a detected propagation conflict implies that no assignment
   extending the assumptions satisfies the database.
3. Define RUP validity and prove that adding a RUP clause preserves
   satisfiability in the required direction.
4. Define RAT validity relative to a designated pivot and prove that RAT
   addition preserves satisfiability (including the pivot-renaming argument).
5. Define deletion as removal of a clause and prove that deleting clauses
   cannot turn a satisfiable database into an unsatisfiable one.
6. Compose accepted proof steps and prove that a database deriving the empty
   clause is unsatisfiable.
7. Separately prove that the Rust parser/step checker refines the Lean
   specification. Until this refinement proof exists, Rust/Lean fixture
   agreement is differential evidence, not formal equivalence.

No theorem name or exported declaration should imply a completed proof until
its body is checked by the pinned Lean toolchain and its axioms are audited.

## Independent reproduction protocol

For each retained UNSAT claim:

1. Freeze the exact DIMACS file and record its SHA-256 digest.
2. Record the solver name, version, complete command line, environment, exit
   status, stdout, stderr, and resource limits.
3. Require the solver to emit a DRAT proof file; do not accept an UNSAT status
   line as a certificate.
4. Preserve the raw proof bytes and record their SHA-256 digest.
5. Verify the proof with the repository Rust checker, supplying the expected
   source digest explicitly.
6. Verify the same proof with a second implementation that is independent of
   this Rust code (for example, a separately installed DRAT-trim build). Record
   its version, command, exit status, and output. Do not count a wrapper around
   this Rust checker as an independent implementation.
7. Repeat from a clean checkout and freshly retrieved immutable input/proof
   artifacts. Compare both digests before comparing outcomes.
8. Include negative controls: mutate the CNF while retaining the old expected
   digest; mutate the proof; truncate the proof; and supply a proof for a
   different CNF. Every negative control must be rejected.
9. Retain a machine-readable dossier linking claim ID, source digest, proof
   digest, solver provenance, both checker versions, commands, outputs, and
   reproduction timestamp.

## Required edge-case matrix

The Rust and independent checker comparison must cover RUP additions, RAT
additions with a nontrivial pivot, tautological resolvents, unit-propagation
chains, empty clauses, deletion of present and absent clauses, duplicate
literals, malformed tokens, out-of-range literals, comments, line wrapping,
and truncated records. Differences must be treated as failures requiring
specification review, not silently normalized away.

## Acceptance gate

The feature is ready for research use only after:

- Rust formatting, tests, and Clippy pass on the exact reviewed commit.
- The independent checker accepts all positive fixtures and rejects all
  negative controls.
- The Lean soundness development compiles with no unreviewed axioms.
- A separate refinement argument or explicitly bounded parser correspondence
  dossier exists.
- The full provenance dossier is reproducible from immutable artifacts.

Until all gates pass, label the feature **experimental finite DRAT checker**.
