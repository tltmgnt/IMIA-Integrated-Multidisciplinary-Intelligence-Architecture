# W27.48 — Operational program semantics and polynomial cost composition

## Purpose

Connect polynomial growth bounds to an explicit execution interface. A run
records a program, input, initial configuration, output, final configuration,
and exact natural-number step count.

## Added Lean interface

`IMIA.Complexity.ProgramCostModel` requires:

- input and output size measures;
- an exact-step run relation;
- output/configuration determinism for a fixed initial state;
- an output-size-versus-input-size-plus-runtime inequality;
- an identity program with a zero-cost execution law;
- sequential composition, including the post-first-stage configuration;
- an exact composition cost law with fixed overhead.

The file proves output uniqueness, a polynomial bound for the identity
program, and closure of polynomial execution bounds under sequential
composition. The composed bound is
`u (n + t n) + t n + overhead`, where `t` and `u` bound the two stages.

## Scope and non-claims

This is an operational *interface*, not a concrete Turing-machine
implementation. The model fields are obligations for any concrete instance.
The output-size inequality and composition law must be justified by that
instance's operational semantics. A polynomial upper bound does not imply
totality; total functional computation is therefore defined separately.
No binary encoding, universal machine, certificate verifier, Cook–Levin
construction, P/NP separation, or Millennium-problem result is claimed.
No bounded computation is accepted as proof.

## Dependency

W27.48 imports `IMIA.Complexity.PolynomialBounds`, now merged into `main`
through PR #776. This branch is rebased onto that merged main commit. The PR
contains only the W27.48 operational-cost module, aggregate import, and this
research note.
