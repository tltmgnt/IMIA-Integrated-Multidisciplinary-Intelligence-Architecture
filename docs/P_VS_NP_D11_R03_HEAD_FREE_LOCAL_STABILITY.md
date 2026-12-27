# D11-R03: head-free local stability

## Purpose

PR #935 established exact finite/infinite update agreement at strict-interior
cells for one layer. This increment proves the local preservation fact needed
to extend that correspondence to a trajectory with a guarded boundary.

## Formal statements

- `localStepCell_eq_center_of_head_free`: if the left, center, and right
  source cells contain no head, the local output equals the center cell.
- `stepConfig_eq_config_of_head_free_neighborhood`: the global semantic
  update leaves a position unchanged when its full three-cell source
  neighborhood is head-free.
- `stepConfig_preserves_blank_at_head_free_neighborhood`: a designated
  blank center cell remains blank under that same condition.

## Proof boundary

These are one-step local lemmas. A full-run finite-window theorem still needs
an induction combining (i) the initial blank-exterior/input-support
condition, (ii) the semantic head-displacement bound from PR #934, and
(iii) a window margin ensuring every update neighborhood used by the
simulation is strictly interior. This PR does not claim that induction,
T-step finite/infinite trajectory equivalence, circuit-size bounds,
uniformity, or any P-vs-NP conclusion.

## Verification

Require the Lean module and aggregate import to compile, with real Lean replay
and all required CI checks passing on the final exact PR head.
