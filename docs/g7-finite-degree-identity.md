# G7 finite-degree polynomial identity certificate

## Formal theorem

`IMIA.FiniteDegreeIdentity` proves that two polynomials over `Int` are equal
when their evaluations agree on a finite set whose cardinality is strictly
greater than the maximum of their natural degrees. A second theorem accepts an
explicit shared degree bound and proves the required cardinality inequality
from that bound.

This is a precise finite-domain criterion. It does not say arbitrary finite
samples establish polynomial equality: the points must be pairwise distinct,
the evaluation equalities must hold, and the sample count must exceed the
degree bound.

## Replay artifact

The Python certificate constructor:
- normalizes constant-first coefficient lists;
- rejects duplicate sample points;
- checks actual Horner evaluations at every supplied point;
- checks the strict sample-count/degree condition;
- records the Lean theorem used for the mathematical implication;
- rejects tampering during replay.

The Python checks are computational evidence for a concrete instance. The
universal implication is supplied by the Lean theorem, and the workflow must
compile the Lean library before this theorem can be treated as formally checked.

## Scope boundary

This establishes a reusable polynomial identity lemma for G7. It is not an
infinite-domain theorem for arbitrary functions, does not remove the need to
justify degree bounds, and is not a solution to any Millennium Prize Problem.

Run Python tests with `PYTHONPATH=src python -m unittest discover -s tests -p 'test_finite_degree_identity.py'`.
