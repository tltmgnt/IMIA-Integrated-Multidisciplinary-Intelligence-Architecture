# Lean 4 / Mathlib pilot

This project is a toolchain and evidence-capture pilot, not a formalization of
any Millennium Prize Problem.

## Pinned versions

- Lean: `leanprover/lean4:v4.37.1` (see `lean-toolchain`)
- Mathlib: `v4.37.1` (see `lakefile.lean`)

The versions are pinned to a matching stable release tag. Update them together
and review the resulting dependency manifest when upgrading.

## Build locally

Install Lean through Elan, then run:

```bash
cd formal/lean
lake update
lake build
```

Commit the generated `lake-manifest.json` when intentionally refreshing the
dependency graph. CI builds the pinned project from its declared dependencies.

## Starter declarations

`IMIA/Basic.lean` contains two elementary natural-number identities. These
check that the Lean kernel and Mathlib dependency are available; they are not
research results.

## Evidence boundary

A successful `lake build` means Lean accepted the declarations in this project
under the pinned compiler and imported environment. It does not show that a
formalized statement is equivalent to a natural-language conjecture, nor that
all intended assumptions were encoded. Record theorem statement, imports,
declared axioms, compiler result, toolchain, repository commit, and artifact
hash in IMIA's formal-check record. Human statement-fidelity and axiom review
remain mandatory. IMIA never promotes a claim automatically because a build
passed.
