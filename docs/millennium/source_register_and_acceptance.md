# Millennium problem source register and proof acceptance gates

This register points to the six official Clay Mathematics Institute problem
descriptions. It deliberately does **not** mark their formal statements as
reviewed or frozen: the PDFs have been located, but must still be snapshotted,
hashed, read in full, and reviewed against the corresponding Lean encodings.

| IMIA track | Official author | Clay problem page | Official description |
|---|---|---|---|
| Riemann Hypothesis | E. Bombieri | https://www.claymath.org/millennium/Riemann-Hypothesis/ | https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf |
| Navier-Stokes | C. L. Fefferman | https://www.claymath.org/millennium/Navier-Stokes-Equation/ | https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf |
| Yang-Mills and mass gap | A. Jaffe and E. Witten | https://www.claymath.org/millennium/yang-mills-the-maths-gap/ | https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf |
| Hodge Conjecture | P. Deligne | https://www.claymath.org/millennium/hodge-conjecture/ | https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf |
| Birch and Swinnerton-Dyer | A. Wiles | https://www.claymath.org/millennium/birch-and-swinnerton-dyer-conjecture/ | https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf |
| P vs NP | S. Cook | https://www.claymath.org/millennium/p-vs-np/ | https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf |

## Status semantics

- `OFFICIAL_PDF_LOCATED_NOT_SNAPSHOTTED`: authoritative URL identified; no local
  immutable copy or content hash has been recorded.
- `SOURCE_REVIEWED`: permitted only after recording a local snapshot path,
  SHA-256, named reviewer, and review-record identifier.
- A source review is not itself a formalization, proof, or proof of equivalence
  between prose and Lean.

## End-to-end proof acceptance pipeline

1. **Source lock:** download the complete official PDF; retain its URL, retrieval
   date, file, SHA-256, and relevant page/section anchors.
2. **Statement transcription:** transcribe the precise theorem target, domains,
   quantifiers, regularity, coefficient fields, boundary conditions, and all
   alternatives. Have a second reviewer compare it to the source.
3. **Definition audit:** define every mathematical object with explicit type,
   assumptions, and scope. Resolve ambiguous terms before theorem declaration.
4. **Known-results ledger:** record established lemmas with bibliographic source,
   exact theorem, hypotheses, and dependency edges. Do not invent dependencies.
5. **Lean formalization:** encode definitions and established lemmas first. The
   open target must remain an explicitly open proposition; no `sorry`, axiomatic
   assumption of the target, or imported untrusted oracle is acceptable.
6. **Kernel check:** run the pinned Lean/Mathlib build; capture commit, toolchain,
   build log, theorem declaration, and `#print axioms` output.
7. **Adversarial review:** check statement fidelity, hidden assumptions,
   circularity, scope changes, classical axioms, and dependency completeness.
8. **Independent reproduction:** a clean checkout must reproduce the proof build.
9. **Claim governance:** only a reviewed, reproducible proof artifact may be
   proposed as a mathematical result. Software CI success is not a solution.
10. **External acceptance:** a Clay prize claim must separately satisfy the
    Institute's publication, elapsed-time, and community-acceptance rules.

## Critical formalization warnings

- Do not infer a valid formal target merely because a Lean proposition compiles.
  A proposition can be vacuous or omit essential mathematical structure.
- In particular, the external Lean Millennium formalization project reports
  known incompleteness in its Hodge and Yang-Mills statement interfaces. Treat
  those as review warnings, not reusable proof targets without independent audit.
- For Navier-Stokes, preserve the exact alternatives and domain/data classes in
  Fefferman's description; do not replace them with a generic PDE regularity
  claim.
- For BSD, distinguish the rank/order-of-vanishing assertion from the full
  leading-term formula.
- For P vs NP, fix the Turing-machine and polynomial-time conventions and the
  exact language quantifiers.
- Finite computation, numerical evidence, simulations, and model-generated
  arguments are research aids, not universal proofs.

Run the registry check:

```bash
python -m imia.millennium_sources --check
pytest -q
```
